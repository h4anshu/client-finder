# CLAUDE.md — Reddit Client Finder
# Project Intelligence File for Claude Code
# Author: Anshu | Last Updated: 2026

---

## WHO YOU ARE WORKING WITH

You are building a production-ready automated Reddit client-finding system
for Anshu — a B.Tech Computer Science student and freelance web developer
based in Lucknow, India. This tool will run 24/7 on GitHub Actions and
monitor Reddit in real-time to find people posting web development
requirements, sending Anshu a digest email every 15 minutes with qualified
leads so he can respond before competitors do.

This is not a learning project. This is a real business tool. Build it
like a senior engineer shipping to production.

---

## WHAT THIS PROJECT DOES

Every 15 minutes, GitHub Actions triggers the script which:

1. Connects to Reddit via PRAW 8.0.1 (official API, read-only, free tier)
2. Searches 12 targeted subreddits using 10+ keyword queries
3. Filters posts to only those made in the last 10 hours
4. Scores each post on a relevance scale (excludes developers offering
   services, keeps only genuine clients posting requirements)
5. Deduplicates using a persistent JSON store of seen post IDs
6. Compiles all qualified leads into a single digest email
7. Sends the email to Anshu via Gmail SMTP
8. Commits updated data files back to the repo
9. Exits cleanly

---

## ABSOLUTE TECH STACK — DO NOT DEVIATE

| Layer            | Technology              | Version   | Reason |
|------------------|------------------------|-----------|--------|
| Language         | Python                 | 3.13      | Latest stable, recommended for new projects 2026 |
| Reddit Library   | PRAW                   | 8.0.1     | Official Reddit API wrapper, free tier |
| Package Manager  | uv                     | latest    | Officially recommended by PRAW docs |
| Email            | Python smtplib         | built-in  | Zero dependencies, Gmail SMTP |
| Scheduler        | GitHub Actions cron    | —         | Free for public repos, unlimited minutes |
| Storage          | JSON + CSV             | —         | Flat files committed to repo, no database |
| Env Secrets      | GitHub Actions Secrets | —         | Never hardcoded |

FORBIDDEN — Do NOT use any of these regardless of what seems convenient:
- Scrapy, BeautifulSoup, Selenium, Playwright (Reddit has an official API)
- agent-reach, rdt-cli, twitter-cli (unnecessary complexity)
- Any database (SQLite, PostgreSQL, MongoDB) — flat files only
- Any paid API or service
- Any third-party email library (sendgrid, mailgun, etc.)
- asyncpraw or async patterns (sync PRAW is sufficient)
- Redis, Celery, or any queue system
- Docker (not needed for this scope)
- Flask, FastAPI, or any web server

---

## PROJECT STRUCTURE — EXACT LAYOUT

Build exactly this structure. No extra files, no missing files.

```
reddit-client-finder/
│
├── CLAUDE.md                          ← This file
│
├── .github/
│   └── workflows/
│       └── find_clients.yml           ← GitHub Actions cron workflow
│
├── finder.py                          ← Main orchestrator script
├── config.py                          ← All configuration (subreddits,
│                                         keywords, scoring, thresholds)
├── scorer.py                          ← Post scoring and filtering logic
├── emailer.py                         ← Email composition and sending
├── storage.py                         ← JSON and CSV read/write logic
├── requirements.txt                   ← praw==8.0.1 (only dependency)
│
├── data/
│   ├── seen_posts.json                ← IDs of already-processed posts
│   └── leads_log.csv                 ← Permanent history of all leads
│
├── .env.example                       ← Template for local development
├── .gitignore                         ← Ignore .env, __pycache__, etc.
└── README.md                          ← Setup instructions
```

---

## MODULE RESPONSIBILITIES — BUILD EACH FULLY

### finder.py (Main Orchestrator)
- Entry point. Runs from top to bottom, no classes needed here.
- Loads config, initialises PRAW in read-only mode
- Calls scorer for each search result
- Collects all leads into a list
- Passes list to emailer
- Updates storage
- Exits with proper return codes (0 = success, 1 = error)
- Full try/except around the entire run with error email on failure
- Logs every action with timestamps to stdout (GitHub Actions captures this)

### config.py (All Configuration Lives Here)
This is the brain of the scoring system. Build it thoroughly.

SUBREDDITS to monitor (all 12):
- forhire
- hiring
- freelance
- slavelabour
- webdev
- entrepreneur
- startups
- smallbusiness
- reactjs
- nextjs
- SideProject
- digitalnomad

HIGH_VALUE_KEYWORDS (score +3 each) — at minimum include:
- "looking for a web developer"
- "need a web developer"
- "hire a web developer"
- "need someone to build"
- "looking to hire"
- "need a freelancer"
- "need a developer"
- "web development project"
- "build my website"
- "build a website"
- "build a web app"
- "need a website built"
- "website redesign"
- "landing page developer"
- "full stack developer needed"
- "react developer needed"
- "next.js developer"
- "willing to pay"
- "budget for this"
- "[hiring]"
- "paid project"
- "hourly rate"
- "fixed price"
- "project budget"

MEDIUM_KEYWORDS (score +1 each) — at minimum include:
- "web developer"
- "web designer"
- "frontend developer"
- "backend developer"
- "full stack"
- "react developer"
- "node.js"
- "nextjs"
- "portfolio website"
- "ecommerce website"
- "shopify"
- "wordpress"
- "custom website"
- "web application"
- "saas"
- "mvp"
- "startup website"
- "remote developer"
- "javascript developer"
- "typescript"
- "api integration"
- "responsive design"
- "mobile friendly"

EXCLUDE_KEYWORDS (immediately discard post if found):
- "[for hire]"
- "for hire"
- "i am a developer"
- "i'm a developer"
- "i am a freelancer"
- "offering services"
- "my portfolio"
- "i can build"
- "i specialize in"
- "rates starting"
- "available for work"
- "hire me"
- "check out my work"
- "my services"
- "i offer"

BONUS SCORING:
- Budget mentioned (regex: \$[\d,]+ or £[\d,]+): +2
- Urgency words (asap, urgent, immediately): +1
- Post has flair containing "hiring": +2
- Title starts with [HIRING]: +3

THRESHOLDS:
- MIN_SCORE_TO_INCLUDE = 3
- MAX_POST_AGE_HOURS = 10
- MAX_RESULTS_PER_QUERY = 25
- SEEN_IDS_LIMIT = 10000 (keep last 10k to avoid file bloat)

SEARCH_QUERIES (run all of these every cycle):
- "looking for web developer"
- "need a website built"
- "hire freelance developer"
- "web development project budget"
- "need react developer"
- "need nextjs developer"
- "looking to hire developer"
- "build website for me"
- "need someone to build website"
- "web app development help"

### scorer.py (Scoring Logic)
- Function: score_post(title: str, body: str) -> tuple[int, list[str]]
- Returns (score, list_of_matched_keywords)
- Case-insensitive matching throughout
- Regex for budget detection
- Clean separation of logic from config (import config)
- Returns (-1, []) if any EXCLUDE_KEYWORD found (signals skip)
- Do NOT hardcode anything — read everything from config.py

### emailer.py (Email Composition)
Build a rich, scannable HTML email. This email is what Anshu reads on his
phone at any time of day. It must be immediately actionable.

Email subject format:
- If leads found: "🎯 {count} New Reddit Lead(s) | {time} IST"
- If no leads: "📭 No New Leads | {time} IST — Reddit Client Finder"

Email body must include for EACH lead:
- Score badge (color-coded: green ≥7, yellow 4-6, orange 3)
- Subreddit name
- Post title (full)
- Time posted (e.g., "Posted 2h 34m ago")
- Matched keywords that triggered the alert
- Post body preview (first 300 characters)
- Author username
- LARGE clickable "Reply Now →" button linking directly to the post
- Horizontal divider between leads

Email footer must include:
- Total leads found this cycle
- Total leads found all-time (from CSV)
- Next run in approximately 15 minutes
- Timestamp of this run in IST (UTC+5:30)

Send the email even if zero leads — the "no leads" email confirms the
system is alive and running. Never silently skip.

On script error, send a separate error email with the full traceback so
Anshu knows something broke.

### storage.py (Persistence)
- load_seen_ids() -> set[str]
- save_seen_ids(ids: set[str]) -> None (keeps last SEEN_IDS_LIMIT)
- append_leads_to_csv(leads: list[dict]) -> None
- get_total_leads_count() -> int
- Handle file-not-found gracefully (first run)
- All file paths relative to script location, not hardcoded absolute paths

### find_clients.yml (GitHub Actions Workflow)
- Trigger: schedule cron `*/15 * * * *`
- Trigger: workflow_dispatch (manual run button)
- Runner: ubuntu-latest
- Python version: 3.13
- Install uv, then use uv to install dependencies
- Set all environment variables from GitHub Secrets
- Run finder.py
- After run: git add data/, git commit, git push (if files changed)
- Use `git diff --quiet` check before committing to avoid empty commits
- Set timeout-minutes: 10 (fail fast if something hangs)
- Continue-on-error: false (we want to know about failures)

---

## PRODUCTION QUALITY STANDARDS

### Error Handling
- Every external call (Reddit API, email send) must be wrapped in
  try/except with specific exception types, not bare except
- PRAW rate limit errors: catch prawcore.exceptions.ResponseException,
  log and exit gracefully
- Email failures: log the error, do NOT crash the entire script
- File I/O errors: handle missing files (first run scenario)
- Never let the script crash silently

### Logging
- Use Python's built-in logging module configured at INFO level
- Every significant action gets a log line with timestamp
- Format: [YYYY-MM-DD HH:MM:SS IST] [LEVEL] message
- GitHub Actions captures stdout — make logs human-readable
- Log: script start, subreddits searched, posts found, posts after filter,
  leads qualified, email sent, files updated, script end with duration

### Code Style
- Type hints on every function signature
- Docstrings on every function (one-line is fine for simple functions)
- No magic numbers — everything in config.py
- No global mutable state
- Functions do one thing
- Module-level constants in SCREAMING_SNAKE_CASE
- Max line length 88 characters (black standard)
- No commented-out code in final output

### Security
- Credentials ONLY via environment variables
- .env file in .gitignore (never committed)
- .env.example committed with placeholder values
- No print statements for sensitive data

### Robustness
- Script must handle Reddit API returning 0 results gracefully
- Script must handle network timeout (set PRAW timeout=30)
- Script must handle duplicate posts across different search queries
  (use seen_ids set to deduplicate within a single run too)
- Script must handle deleted posts (author = [deleted])

---

## ENVIRONMENT VARIABLES

The script reads these from environment (GitHub Secrets in production,
.env file in local development):

```
REDDIT_CLIENT_ID        # From reddit.com/prefs/apps
REDDIT_CLIENT_SECRET    # From reddit.com/prefs/apps
EMAIL_SENDER            # Gmail address sending the alerts
EMAIL_PASSWORD          # Gmail App Password (16 chars, not login password)
EMAIL_RECEIVER          # Gmail address receiving the alerts
```

Validate all five are present at startup. If any missing, log a clear
error message naming the missing variable and exit with code 1.

---

## WHAT PRODUCTION READY MEANS FOR THIS PROJECT

Production ready means:

1. First-time setup takes less than 10 minutes following README.md
2. The script runs unattended for months without intervention
3. If Reddit API changes rate limits, the script degrades gracefully
4. If email fails one cycle, the next cycle succeeds independently
5. The data files grow predictably (seen_ids capped, CSV append-only)
6. No secret ever appears in logs, commits, or error messages
7. GitHub Actions workflow never exceeds the free tier limits
8. Every email Anshu receives is immediately actionable — no noise
9. The leads log CSV is importable into Excel/Sheets without cleaning
10. README explains setup so clearly a non-technical person could do it

---

## WHAT NOT TO BUILD

Do NOT add:
- A web dashboard or UI of any kind
- A database
- A Telegram/WhatsApp/Slack notification system (email only)
- Machine learning or AI scoring (keyword scoring is enough)
- Twitter/LinkedIn monitoring (Reddit only, per requirements)
- User accounts or multi-user support
- An API endpoint
- Docker configuration
- Tests (not in scope for this project)
- CI/CD beyond the one GitHub Actions workflow

If you think something not in this spec would significantly improve the
tool, note it in a comment in the relevant file but do not implement it
without explicit instruction.

---

## LEAD DATA SCHEMA

Each lead passed between modules is a plain Python dict:

```python
{
    "post_id":      str,   # Reddit post ID (e.g., "1abc23")
    "title":        str,   # Full post title
    "body":         str,   # Post selftext (may be empty for link posts)
    "author":       str,   # Reddit username or "[deleted]"
    "subreddit":    str,   # Subreddit name without r/
    "url":          str,   # Full Reddit permalink
    "score":        int,   # Relevance score from scorer.py
    "keywords":     list,  # List of matched keyword strings
    "posted_ago":   str,   # Human-readable e.g. "2h 34m ago"
    "created_utc":  float, # Unix timestamp from Reddit
    "found_at":     str,   # ISO timestamp when WE found it
}
```

---

## LOCAL DEVELOPMENT SETUP

README.md must include these exact steps:

```
1. Clone the repo
2. Install uv: pip install uv
3. Install dependencies: uv pip install -r requirements.txt
4. Copy .env.example to .env and fill in your credentials
5. Get Reddit API keys: reddit.com/prefs/apps → Create App → Script type
6. Get Gmail App Password: myaccount.google.com → Security →
   2-Step Verification → App Passwords → Select app: Mail
7. Run locally: python finder.py
8. Check data/leads_log.csv for results
```

---

## GITHUB ACTIONS DEPLOYMENT

README.md must also include:

```
1. Push this repo to GitHub (can be public or private)
2. Go to: Settings → Secrets and variables → Actions → New repository secret
3. Add all 5 secrets (REDDIT_CLIENT_ID, REDDIT_CLIENT_SECRET,
   EMAIL_SENDER, EMAIL_PASSWORD, EMAIL_RECEIVER)
4. Go to Actions tab → enable workflows if prompted
5. Click "Run workflow" to test manually before waiting 15 minutes
6. Check the Actions log to confirm it ran successfully
7. Done — runs every 15 minutes automatically forever
```

---

## KNOWN LIMITATIONS TO DOCUMENT

Document these in README.md under a "Known Limitations" section:

- GitHub Actions cron can be delayed 10-30 minutes during peak hours —
  this is normal and not a bug
- GitHub disables scheduled workflows after 60 days of repo inactivity —
  make a dummy commit once a month to prevent this
- Reddit free API returns max 100 results per search query — sufficient
  for our needs but means very old posts may not appear
- Gmail SMTP may mark emails as spam initially — add sender to contacts
- The 10-hour filter means if the script was down for >10 hours, those
  posts are permanently missed

---

## FINAL CHECKLIST BEFORE CONSIDERING DONE

Before you consider this project complete, verify:

- [ ] All 5 Python files exist and are fully implemented
- [ ] find_clients.yml workflow is complete and correct
- [ ] requirements.txt has exactly one entry: praw==8.0.1
- [ ] .env.example has all 5 variables with placeholder values
- [ ] .gitignore includes .env, __pycache__, *.pyc, data/*.json (optional)
- [ ] README.md has local setup and GitHub deployment instructions
- [ ] Email HTML renders properly (test by sending to yourself)
- [ ] No credentials anywhere except .env and GitHub Secrets
- [ ] seen_posts.json handles first-run (file doesn't exist yet)
- [ ] leads_log.csv handles first-run (file doesn't exist yet)
- [ ] Script exits 0 on success, 1 on failure
- [ ] Error email sends on script failure
- [ ] IST timezone used in all displayed timestamps
- [ ] All log lines include timestamps
- [ ] Config is the single source of truth for all constants
