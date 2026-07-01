# Project Context — Reddit Client Finder
# Last updated: 2026-07-01

---

## What This Project Is

Automated Reddit lead-finder for Anshu (freelance web dev, Lucknow).
Runs every 15 minutes via GitHub Actions, scans 12 subreddits for people
posting web development requirements, scores posts by relevance, and sends
a digest email to anshumish0606@gmail.com with clickable "Reply Now" links.

Repo: https://github.com/h4anshu/client-finder
Tech: Python 3.13 · PRAW 8.0.1 · GitHub Actions · Gmail SMTP · JSON + CSV

---

## Current Status: BUILD COMPLETE — AWAITING LIVE CREDENTIAL TEST

---

## What Is Done (100%)

### Code — All 5 Python modules fully implemented and committed

| File | Lines | Status |
|------|-------|--------|
| config.py | 190 | Complete — all 12 subreddits, 10 queries, 24+23+15 keywords, all constants |
| storage.py | 68 | Complete — JSON dedup store + CSV leads log, first-run safe |
| scorer.py | 58 | Complete — exclude → high-value (+3) → medium (+1) → budget (+2) → urgency (+1) |
| emailer.py | 290 | Complete — inline-CSS HTML email, Gmail SMTP, error email function |
| finder.py | 402 | Complete — orchestrator with 8-min timeout, IST logging, error handling |

### Infrastructure — All support files committed

| File | Status |
|------|--------|
| .github/workflows/find_clients.yml | Complete — cron */15, [skip ci] commit, all secrets wired |
| requirements.txt | `praw==8.0.1` only |
| .env.example | All 5 variables with placeholders |
| .gitignore | .env, pycache, etc. |
| README.md | Full setup + deployment + 7 troubleshooting items |
| data/.gitkeep | Directory tracked in git |

### Verified

- All 8 quality gates passed (syntax, no hardcoding, first-run safety,
  dedup correctness, email HTML, no credentials, [skip ci], final checklist)
- Dry-run: scorer, emailer, storage all work without network calls
- Sample lead scored 16/24 on a "[HIRING] React dev — $3k budget" post
- Email HTML builds to 5,914 chars with inline CSS, Reply Now button, score badges
- Committed: `6a02284` — pushed to origin/main

---

## What Is Remaining

### Step 1 — Fill local .env (10 min, one-time)

File exists at `d:\client fiender\.env` but has placeholder values.
Replace with real credentials:

```
REDDIT_CLIENT_ID      → reddit.com/prefs/apps → Create App (Script type)
                        Copy the ID under the app name
REDDIT_CLIENT_SECRET  → Same page, "secret" field
EMAIL_SENDER          → anshumish0606@gmail.com
EMAIL_PASSWORD        → 16-char App Password from:
                        myaccount.google.com → Security → 2-Step → App Passwords
EMAIL_RECEIVER        → anshumish0606@gmail.com
```

### Step 2 — First local live test

Run in PowerShell (loads .env and runs the script):

```powershell
cd "d:\client fiender"
Get-Content .env | Where-Object { $_ -notmatch "^#" -and $_ -match "=" } |
  ForEach-Object { $k,$v = $_ -split "=",2; [System.Environment]::SetEnvironmentVariable($k,$v) }
python finder.py
```

Expected: script runs in ~25-30s, email arrives in inbox within 30s of finish.
Check `data/seen_posts.json` and `data/leads_log.csv` are created after the run.

### Step 3 — Add GitHub Secrets (5 min)

URL: https://github.com/h4anshu/client-finder/settings/secrets/actions

Add the same 5 values as repository secrets:
- REDDIT_CLIENT_ID
- REDDIT_CLIENT_SECRET
- EMAIL_SENDER
- EMAIL_PASSWORD
- EMAIL_RECEIVER

### Step 4 — First GitHub Actions run

Go to: https://github.com/h4anshu/client-finder/actions
Click "Reddit Client Finder" → "Run workflow" → "Run workflow"
Watch the log. After it finishes, a data commit appears in the repo.
The cron then takes over — runs automatically every 15 minutes forever.

---

## Architecture Quick Reference

```
finder.py (entry point)
  ├── validates 5 env vars
  ├── inits PRAW (12 subreddits joined as "sub1+sub2+…")
  ├── loads seen_ids ← storage.load_seen_ids()
  ├── runs 10 queries → 10 API calls total
  │     for each post:
  │       - skip if in seen_ids (dedup)
  │       - skip if age > 10h
  │       - scorer.score_post(title, body) → (score, keywords)
  │       - skip if score == -1 (developer ad) or < 3
  │       - add to leads list
  ├── sort leads by score desc
  ├── emailer.send_leads_email(leads, total_ever)  ← always sends
  ├── storage.save_seen_ids(seen_ids)
  └── storage.append_leads_to_csv(leads)

Lead dict schema: post_id, title, body, author, subreddit, url,
                  score, keywords, posted_ago, created_utc, found_at
```

## Key Design Decisions

- **10 API calls/cycle** (not 120): all 12 subreddits joined with `+`
  and searched once per query — well within Reddit's 100 req/min free tier
- **[skip ci]** in data commit message prevents GitHub Actions infinite loop
- **signal.alarm(480)** gives an 8-minute hard kill on Linux (GitHub Actions);
  gracefully skipped on Windows via try/except AttributeError
- **Always send email** — even zero-lead cycle sends a health-check email
- **IST timezone** defined in config.py as
  `datetime.timezone(datetime.timedelta(hours=5, minutes=30))`
- **Inline CSS only** in email HTML — Gmail strips `<style>` blocks

---

## Known Issues / Watch Points

- GitHub Actions cron can be 10-30 min late during peak hours — normal
- Repo inactivity for 60 days disables the cron — make a dummy commit monthly
- `.env` is gitignored (never committed) — credentials live only in GitHub Secrets
- First run creates `data/seen_posts.json` and `data/leads_log.csv` automatically
- If `seen_posts.json` is deleted, next run re-processes all recent posts (self-corrects)

---

## Conversation History Summary

Session 1 (2026-06-30 → 2026-07-01):
- Built the entire project from scratch following CLAUDE.md spec
- Phases 0-8 completed in order: plan → scaffold → config → storage →
  scorer → emailer → finder → GitHub Actions → supporting files
- All 8 quality gates passed
- Code committed (6a02284) and pushed to github.com/h4anshu/client-finder
- Local .env created from template — credentials not yet filled in
- Remaining: fill .env, run live test, add GitHub Secrets, trigger workflow
