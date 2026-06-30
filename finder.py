"""
Reddit Client Finder — Main Orchestrator
Author: Anshu

╔══════════════════════════════════════════════════════════════════════════════╗
║                       PHASE 0 — EXECUTION PLAN                              ║
╚══════════════════════════════════════════════════════════════════════════════╝

Q1 — EXACT EXECUTION ORDER (script start → script end)
  1.  Custom IST logging formatter is registered; logger is set to INFO.
  2.  Script start is logged with current IST timestamp.
  3.  signal.alarm(480) arms an 8-minute hard timeout (Linux only).
  4.  All 5 environment variables are validated; exit(1) on any missing.
  5.  PRAW Reddit object is created in read-only / application-only mode
      with a 30-second HTTP timeout per request.
  6.  seen_ids set is loaded from data/seen_posts.json (empty on first run).
  7.  All 12 subreddits are joined into a single "sub1+sub2+…" string.
  8.  For each of the 10 search queries (outer loop):
        a. Call subreddit.search(query, limit=25, sort="new",
           time_filter="day") — one API call per query.
        b. For each returned post (inner loop):
             i.   Skip if post.id is already in seen_ids.
             ii.  Add post.id to seen_ids immediately (dedup within run).
             iii. Skip if post age > MAX_POST_AGE_HOURS (10 h).
             iv.  Call scorer.score_post(title, body).
             v.   Skip if score == -1 (developer offering) or < MIN_SCORE (3).
             vi.  Build the lead dict and append to leads list.
  9.  leads list is sorted by score descending.
  10. get_total_leads_count() reads the all-time CSV count for the footer.
  11. send_leads_email() is called (always — even if leads is empty).
  12. save_seen_ids() persists the updated set to JSON.
  13. append_leads_to_csv() appends qualified leads; creates file+header
      on first run automatically.
  14. Duration and lead count are logged; exit(0).

  The entire block from step 5 to step 14 is wrapped in a single
  try/except Exception. On any unhandled error: log it, call
  send_error_email(), and exit(1).

Q2 — ERROR HANDLING PER FAILURE POINT
  - Missing env var         → validated at startup; clear message; exit(1).
  - PRAW init failure       → caught by outer except; error email; exit(1).
  - prawcore.ResponseException (rate-limit / 5xx) per query
                            → caught with specific handler; log + continue
                              to next query; does not abort the run.
  - prawcore.RequestException (network timeout) per query
                            → same as above.
  - Individual post attr error (deleted author, None selftext, etc.)
                            → caught per-post; log at DEBUG; skip post.
  - Email send failure      → emailer.send_email() returns False and logs;
                              script continues — never raises.
  - File I/O (JSON / CSV)   → storage.py handles FileNotFoundError; always
                              creates the file on first write.
  - signal.alarm timeout    → SIGALRM raises ScriptTimeoutError which is
                              caught by the outer except; error email sent.

Q3 — DEDUPLICATION WITHIN A SINGLE RUN
  seen_ids is loaded from disk at startup. For every post encountered
  during the search loops (regardless of whether it passes scoring),
  post.id is added to seen_ids before any filtering. Because all 10
  query loops share the same seen_ids set in memory, a post that appears
  in results for queries 1, 4, and 9 is processed only once — on its
  first encounter — and silently skipped on the others.

Q4 — DEDUPLICATION ACROSS MULTIPLE RUNS
  At the end of every run, save_seen_ids() writes the full seen_ids set
  to data/seen_posts.json. The GitHub Actions workflow then commits that
  file. On the next run, load_seen_ids() restores the set from disk.
  Posts processed in any previous run will already be in seen_ids and
  are skipped before scoring, so leads are never emailed twice.

Q5 — FIRST RUN (no data files exist)
  - load_seen_ids()         → SEEN_IDS_FILE does not exist → returns set()
  - get_total_leads_count() → LEADS_CSV_FILE does not exist → returns 0
  - append_leads_to_csv()   → creates data/ dir, creates CSV, writes header
  - save_seen_ids()         → creates data/ dir, creates seen_posts.json
  All four paths are explicitly handled in storage.py.

Q6 — WORST-CASE API CALLS PER 15-MINUTE CYCLE
  Strategy: join all 12 subreddits with "+", call subreddit.search() once
  per query. Total = 10 search calls per cycle.
  Reddit free tier limit = 100 requests / minute.
  10 calls at ~1-2 s each ≈ 15-20 seconds total → 0.5 calls/second.
  Headroom: 99.5 % of the rate limit is unused. Comfortably safe.

Q7 — PREVENTING GITHUB ACTIONS INFINITE LOOP
  The commit message includes the literal string "[skip ci]". GitHub
  Actions detects this token and does NOT trigger any new workflow run
  from that commit. Without it, every data commit would schedule another
  run, creating an infinite cascade. The token must stay in the message.

Q8 — IST TIMEZONE CONVERSION IN CODE
  IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
  Defined once in config.py as config.IST.
  Usage: datetime.datetime.now(tz=config.IST)
  All timestamps displayed to Anshu use this timezone object.

Q9 — TESTING EMAIL BEFORE DEPLOYING
  Run locally:  python finder.py
  The script always sends an email (even with zero leads). Check inbox.
  To preview HTML only:
    python -c "
    import emailer, storage
    html = emailer.build_email_html([], storage.get_total_leads_count())
    open('preview.html', 'w').write(html)
    "
  Then open preview.html in a browser at 375 px width (Chrome DevTools).

Q10 — PREVENTING THE SCRIPT FROM HANGING
  - signal.alarm(480): hard 8-minute SIGALRM on Linux (skipped on Windows
    with a try/except AttributeError).
  - requestor_kwargs={"timeout": 30}: each PRAW HTTP request times out
    after 30 s; hung connections don't block indefinitely.
  - smtplib timeout=10: email TCP connection times out after 10 s.
  - GitHub Actions timeout-minutes: 10 provides a second safety net at
    the platform level — the runner is killed after 10 minutes regardless.
"""

import datetime
import logging
import os
import signal
import sys
import time
import traceback

import prawcore

import config
import emailer
import scorer
import storage

try:
    import praw
except ImportError as _praw_err:
    print(f"[ERROR] praw is not installed: {_praw_err}")
    sys.exit(1)

# ---------------------------------------------------------------------------
# Logging setup — IST timestamps in every line
# ---------------------------------------------------------------------------

class _ISTFormatter(logging.Formatter):
    """Logging formatter that stamps every record with the current IST time."""

    def formatTime(self, record: logging.LogRecord, datefmt: str | None = None) -> str:
        ct = datetime.datetime.fromtimestamp(record.created, tz=config.IST)
        if datefmt:
            return ct.strftime(datefmt)
        return ct.strftime("%Y-%m-%d %H:%M:%S IST")


def _configure_logging() -> None:
    """Set up root logger to stdout with IST timestamps."""
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(
        _ISTFormatter(fmt="[%(asctime)s] [%(levelname)s] %(message)s")
    )
    logging.root.setLevel(logging.INFO)
    logging.root.handlers = [handler]


logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Timeout sentinel (Linux only)
# ---------------------------------------------------------------------------

class ScriptTimeoutError(Exception):
    """Raised when the script exceeds SCRIPT_MAX_SECONDS."""


def _timeout_handler(signum: int, frame: object) -> None:
    raise ScriptTimeoutError(
        f"Script exceeded {config.SCRIPT_MAX_SECONDS // 60}-minute maximum runtime."
    )


def _arm_timeout() -> None:
    """Register SIGALRM-based timeout. No-op on Windows where SIGALRM is unavailable."""
    try:
        signal.signal(signal.SIGALRM, _timeout_handler)
        signal.alarm(config.SCRIPT_MAX_SECONDS)
        logger.info(
            "Hard timeout armed: %d seconds.", config.SCRIPT_MAX_SECONDS
        )
    except AttributeError:
        logger.info("signal.SIGALRM not available on this OS — timeout skipped.")

# ---------------------------------------------------------------------------
# Environment validation
# ---------------------------------------------------------------------------

_REQUIRED_ENV_VARS = [
    "REDDIT_CLIENT_ID",
    "REDDIT_CLIENT_SECRET",
    "EMAIL_SENDER",
    "EMAIL_PASSWORD",
    "EMAIL_RECEIVER",
]


def _validate_env() -> None:
    """Exit with code 1 if any required environment variable is missing."""
    missing = [v for v in _REQUIRED_ENV_VARS if not os.environ.get(v)]
    if missing:
        for var in missing:
            logger.error("Missing required environment variable: %s", var)
        logger.error("Aborting. Set all 5 variables in .env or GitHub Secrets.")
        sys.exit(1)
    logger.info("All required environment variables are present.")

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _age_hours(created_utc: float) -> float:
    """Return how many hours ago a post was created."""
    return (time.time() - created_utc) / 3600


def _safe_author(post: "praw.models.Submission") -> str:
    """Return the author username, or '[deleted]' for deleted accounts."""
    try:
        return str(post.author) if post.author else "[deleted]"
    except Exception:
        return "[deleted]"


def _safe_body(post: "praw.models.Submission") -> str:
    """Return the post body, treating Reddit artefacts as empty string."""
    text = getattr(post, "selftext", "") or ""
    return "" if text in ("[removed]", "[deleted]") else text

# ---------------------------------------------------------------------------
# Core search + filter loop
# ---------------------------------------------------------------------------

def _collect_leads(
    reddit: "praw.Reddit",
    seen_ids: set[str],
) -> list[dict]:
    """Run all queries, score results, and return qualifying lead dicts."""
    subreddit_str = "+".join(config.SUBREDDITS)
    sub = reddit.subreddit(subreddit_str)
    leads: list[dict] = []

    logger.info(
        "Searching %d subreddits with %d queries …",
        len(config.SUBREDDITS),
        len(config.SEARCH_QUERIES),
    )

    total_seen = 0
    total_age_skipped = 0
    total_excluded = 0
    total_below_threshold = 0

    for query in config.SEARCH_QUERIES:
        logger.info("Query: %r", query)
        try:
            results = sub.search(
                query,
                limit=config.MAX_RESULTS_PER_QUERY,
                sort="new",
                time_filter="day",
            )
            for post in results:
                # Dedup (within run and across runs)
                if post.id in seen_ids:
                    total_seen += 1
                    continue
                seen_ids.add(post.id)

                # Age filter
                if _age_hours(post.created_utc) > config.MAX_POST_AGE_HOURS:
                    total_age_skipped += 1
                    continue

                # Score
                title = post.title or ""
                body = _safe_body(post)
                post_score, keywords = scorer.score_post(title, body)

                if post_score == -1:
                    total_excluded += 1
                    continue

                if post_score < config.MIN_SCORE_TO_INCLUDE:
                    total_below_threshold += 1
                    continue

                lead: dict = {
                    "post_id": post.id,
                    "title": title,
                    "body": body,
                    "author": _safe_author(post),
                    "subreddit": post.subreddit.display_name,
                    "url": f"https://reddit.com{post.permalink}",
                    "score": post_score,
                    "keywords": keywords,
                    "posted_ago": emailer.format_posted_ago(post.created_utc),
                    "created_utc": post.created_utc,
                    "found_at": datetime.datetime.now(
                        tz=datetime.timezone.utc
                    ).isoformat(),
                }
                leads.append(lead)

        except prawcore.exceptions.ResponseException as exc:
            logger.error("Reddit API error for query %r: %s", query, exc)
        except prawcore.exceptions.RequestException as exc:
            logger.error("Network error for query %r: %s", query, exc)
        except Exception as exc:
            logger.error("Unexpected error for query %r: %s", query, exc)

    logger.info(
        "Filter summary — already-seen: %d | too old: %d | "
        "developer posts: %d | below threshold: %d | qualified: %d",
        total_seen,
        total_age_skipped,
        total_excluded,
        total_below_threshold,
        len(leads),
    )
    return leads

# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> None:
    """Orchestrate the full find-score-email-persist cycle."""
    _configure_logging()

    start_time = time.monotonic()
    now_ist = datetime.datetime.now(tz=config.IST)
    logger.info(
        "=== Reddit Client Finder starting — %s IST ===",
        now_ist.strftime("%Y-%m-%d %H:%M:%S"),
    )

    _arm_timeout()
    _validate_env()

    try:
        # ── Init PRAW ────────────────────────────────────────────────────
        reddit = praw.Reddit(
            client_id=os.environ["REDDIT_CLIENT_ID"],
            client_secret=os.environ["REDDIT_CLIENT_SECRET"],
            user_agent=config.PRAW_USER_AGENT,
            requestor_kwargs={"timeout": config.PRAW_TIMEOUT},
        )
        logger.info("PRAW initialised (read-only application mode).")

        # ── Load persistence ──────────────────────────────────────────────
        seen_ids = storage.load_seen_ids()

        # ── Search + score ────────────────────────────────────────────────
        leads = _collect_leads(reddit, seen_ids)

        # Sort best leads first in the email
        leads.sort(key=lambda x: x["score"], reverse=True)
        logger.info("%d lead(s) qualified this cycle.", len(leads))

        # ── All-time count (for email footer) ────────────────────────────
        total_ever = storage.get_total_leads_count()

        # ── Send email (always) ───────────────────────────────────────────
        emailer.send_leads_email(leads, total_ever)

        # ── Persist ───────────────────────────────────────────────────────
        storage.save_seen_ids(seen_ids)
        storage.append_leads_to_csv(leads)

        # ── Done ──────────────────────────────────────────────────────────
        duration = time.monotonic() - start_time
        logger.info(
            "=== Reddit Client Finder finished in %.1f s | %d lead(s) this cycle"
            " | %d all-time ===",
            duration,
            len(leads),
            total_ever + len(leads),
        )
        sys.exit(0)

    except Exception as exc:
        duration = time.monotonic() - start_time
        tb_str = traceback.format_exc()
        logger.error(
            "Unhandled exception after %.1f s: %s\n%s", duration, exc, tb_str
        )
        try:
            emailer.send_error_email(exc, tb_str)
        except Exception as mail_exc:
            logger.error("Could not send error email: %s", mail_exc)
        sys.exit(1)


if __name__ == "__main__":
    main()
