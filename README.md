# Reddit Client Finder

Automated Reddit monitor that finds people posting web development requirements and sends a digest email to Anshu every 15 minutes so he can reply before competitors do.

---

## How It Works

1. **GitHub Actions triggers** the script every 15 minutes via cron schedule
2. **PRAW connects** to the Reddit API in read-only mode (official API, free tier)
3. **10 search queries** run across 12 targeted subreddits simultaneously
4. **Age filter** discards any post older than 10 hours — only fresh leads matter
5. **Scorer** rates each post on a keyword-based relevance scale and discards posts from developers advertising services
6. **Deduplicator** skips posts already seen in previous runs (persisted in `data/seen_posts.json`)
7. **Email is always sent** — a lead digest if there are results, or a health-check email if not
8. **Data files are committed** back to the repo so deduplication persists across runs
9. **Exits cleanly** with code 0 on success, 1 on error (error emails include the full traceback)

---

## What You'll Need

- A GitHub account (free)
- A Reddit account
- A Gmail account with 2-Step Verification enabled
- Python 3.13 (for local testing only — GitHub Actions installs it automatically)

---

## Local Setup

```bash
# 1. Clone the repo
git clone <your-repo-url>
cd reddit-client-finder

# 2. Install uv
pip install uv

# 3. Install dependencies
uv pip install -r requirements.txt

# 4. Copy the example env file
cp .env.example .env
# Then fill in your credentials (see steps 5 and 6 below)

# 5. Get Reddit API keys
#    Go to: https://reddit.com/prefs/apps
#    Click "Create App" → choose "Script" type
#    Set redirect URI to: http://localhost:8080
#    Copy the client_id (under the app name) and client_secret

# 6. Get Gmail App Password
#    Go to: https://myaccount.google.com/security
#    Under "How you sign in to Google" → 2-Step Verification
#    Scroll down → App Passwords → Select app: Mail → Generate
#    Copy the 16-character password (spaces included is fine)

# 7. Run locally
python finder.py

# 8. Check results
cat data/leads_log.csv
```

---

## GitHub Deployment

```
1. Push this repo to GitHub (public or private — both work)

2. Go to: Settings → Secrets and variables → Actions → New repository secret

3. Add these 5 secrets one by one:
   - REDDIT_CLIENT_ID      (from reddit.com/prefs/apps)
   - REDDIT_CLIENT_SECRET  (from reddit.com/prefs/apps)
   - EMAIL_SENDER          (your Gmail address)
   - EMAIL_PASSWORD        (your 16-char Gmail App Password)
   - EMAIL_RECEIVER        (where to receive alerts — can be the same as sender)

4. Go to the Actions tab → click "I understand my workflows, go ahead and enable them"
   (if prompted)

5. Click "Reddit Client Finder" → "Run workflow" → "Run workflow"
   to trigger a manual test run before waiting for the schedule

6. Watch the Actions log to confirm it ran successfully and an email arrived

7. Done — the script now runs every 15 minutes automatically, forever
```

The exact URL to add secrets: `https://github.com/<your-username>/<your-repo>/settings/secrets/actions`

---

## Subreddits Monitored

| Subreddit | Why |
|-----------|-----|
| r/forhire | Direct job postings from clients |
| r/hiring | Companies and individuals hiring |
| r/freelance | Freelance gig requests |
| r/slavelabour | Budget-friendly job requests |
| r/webdev | Web developers and clients mix here |
| r/entrepreneur | Founders looking to build products |
| r/startups | Early-stage companies needing dev work |
| r/smallbusiness | Small business owners needing websites |
| r/reactjs | React-specific project requests |
| r/nextjs | Next.js-specific project requests |
| r/SideProject | People building and needing help with projects |
| r/digitalnomad | Remote work opportunities |

---

## How Scoring Works

Each post is scored before being included in the digest. Posts scoring below 3 are silently discarded.

**Exclude keywords (score = -1, post skipped immediately):**
Posts containing phrases like "for hire", "my portfolio", "i can build", "offering services", "hire me" etc. are instantly discarded — these are developers advertising, not clients hiring.

**High-value keywords (+3 each):**
"looking for a web developer", "need a website built", "build a web app", "react developer needed", "willing to pay", "project budget", "[hiring]", and 16 more.

**Medium keywords (+1 each):**
"web developer", "wordpress", "ecommerce website", "saas", "mvp", "api integration", and 17 more.

**Bonus scoring:**
- `$` or `£` amount mentioned → +2 (budget signals serious intent)
- Words like "asap", "urgent", "immediately" → +1
- Title starts with `[HIRING]` → +3
- Post flair contains "hiring" → +2

**Minimum score to appear in email: 3**

---

## Email Preview

Every run sends one email. If leads are found:

- **Header**: orange banner showing lead count and subreddits searched
- **Lead cards**: one card per lead, sorted by score (best first)
  - Colour-coded score badge: 🟢 green (≥7), 🟡 yellow (4–6), 🟠 orange (3)
  - Subreddit name and time posted
  - Full post title
  - Author username
  - Keyword signals that triggered the alert
  - First 300 characters of the post body
  - Large **Reply Now →** button linking directly to the Reddit post
- **Footer**: leads this cycle / all-time count / next run in ~15 min / IST timestamp

If no leads are found, a green "System Healthy" email is sent to confirm the script ran successfully — no silent failures.

On script crash, a red error email includes the exception type, message, and full Python traceback.

---

## Known Limitations

- **GitHub Actions cron delay**: The scheduler can be 10–30 minutes late during peak hours on GitHub's infrastructure. This is normal and not a bug — posts are still found as long as they're under 10 hours old.

- **60-day inactivity shutdown**: GitHub automatically disables scheduled workflows after 60 days if the repo has no activity. Make a dummy commit (e.g., edit the README) once a month to prevent this.

- **Reddit API result cap**: The free Reddit API returns a maximum of 100 results per search query. Very old posts (even within the 10-hour window) may not appear if the subreddit has >100 newer posts. For active subreddits this rarely matters since we sort by "new".

- **Gmail spam filter**: The first few emails from a new sender address may land in spam. Add the sender to your contacts to train Gmail.

- **Downtime gap**: If the script was down for more than 10 hours (e.g., GitHub Actions outage), posts from that window are permanently missed. The 10-hour filter is intentional — stale leads are not actionable.

---

## Troubleshooting

**1. "Missing required environment variable" in the Actions log**
You haven't added all 5 secrets. Go to Settings → Secrets → Actions and confirm all five are listed with no typos.

**2. Gmail SMTP authentication failed**
You're using your Gmail login password instead of an App Password. App Passwords are 16 characters and look like `xxxx xxxx xxxx xxxx`. Generate one at myaccount.google.com → Security → 2-Step Verification → App Passwords.

**3. No email received after a successful run**
Check your spam folder. Add the `EMAIL_SENDER` address to your contacts. Also check that `EMAIL_RECEIVER` is set to the correct address.

**4. Script runs but finds 0 leads every time**
This is normal if no one posted relevant requests recently. Wait a few hours and check again. If it persists for more than 24 hours, run locally with `python finder.py` and check the log output — it shows how many posts were seen, filtered, and scored.

**5. "praw is not installed" error**
Run `uv pip install -r requirements.txt` in the project directory. If using GitHub Actions, check that the "Install dependencies" step succeeded in the Actions log.

**6. Duplicate leads appearing in emails**
This shouldn't happen — but if `data/seen_posts.json` is deleted or corrupted, the deduplication state is lost. The next run will treat all recent posts as new. This self-corrects from the second run onwards.

**7. GitHub Actions cron never triggers**
If the repo is new and has no workflow runs, GitHub sometimes takes up to 1 hour to activate scheduled triggers. Use the "Run workflow" button (workflow_dispatch) to trigger a manual run first.
