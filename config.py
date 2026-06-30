"""All configuration constants for Reddit Client Finder. Nothing is hardcoded elsewhere."""
import datetime
import re
from pathlib import Path

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
SEEN_IDS_FILE = DATA_DIR / "seen_posts.json"
LEADS_CSV_FILE = DATA_DIR / "leads_log.csv"

# ---------------------------------------------------------------------------
# Timezone
# ---------------------------------------------------------------------------
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))

# ---------------------------------------------------------------------------
# Reddit
# ---------------------------------------------------------------------------
SUBREDDITS: list[str] = [
    "forhire",
    "hiring",
    "freelance",
    "slavelabour",
    "webdev",
    "entrepreneur",
    "startups",
    "smallbusiness",
    "reactjs",
    "nextjs",
    "SideProject",
    "digitalnomad",
]

SEARCH_QUERIES: list[str] = [
    "looking for web developer",
    "need a website built",
    "hire freelance developer",
    "web development project budget",
    "need react developer",
    "need nextjs developer",
    "looking to hire developer",
    "build website for me",
    "need someone to build website",
    "web app development help",
]

# ---------------------------------------------------------------------------
# Keywords
# ---------------------------------------------------------------------------
HIGH_VALUE_KEYWORDS: list[str] = [
    "looking for a web developer",
    "need a web developer",
    "hire a web developer",
    "need someone to build",
    "looking to hire",
    "need a freelancer",
    "need a developer",
    "web development project",
    "build my website",
    "build a website",
    "build a web app",
    "need a website built",
    "website redesign",
    "landing page developer",
    "full stack developer needed",
    "react developer needed",
    "next.js developer",
    "willing to pay",
    "budget for this",
    "[hiring]",
    "paid project",
    "hourly rate",
    "fixed price",
    "project budget",
]

MEDIUM_KEYWORDS: list[str] = [
    "web developer",
    "web designer",
    "frontend developer",
    "backend developer",
    "full stack",
    "react developer",
    "node.js",
    "nextjs",
    "portfolio website",
    "ecommerce website",
    "shopify",
    "wordpress",
    "custom website",
    "web application",
    "saas",
    "mvp",
    "startup website",
    "remote developer",
    "javascript developer",
    "typescript",
    "api integration",
    "responsive design",
    "mobile friendly",
]

EXCLUDE_KEYWORDS: list[str] = [
    "[for hire]",
    "for hire",
    "i am a developer",
    "i'm a developer",
    "i am a freelancer",
    "offering services",
    "my portfolio",
    "i can build",
    "i specialize in",
    "rates starting",
    "available for work",
    "hire me",
    "check out my work",
    "my services",
    "i offer",
]

# ---------------------------------------------------------------------------
# Scoring weights
# ---------------------------------------------------------------------------
HIGH_VALUE_SCORE: int = 3
MEDIUM_SCORE: int = 1
BUDGET_SCORE: int = 2
URGENCY_SCORE: int = 1
HIRING_FLAIR_SCORE: int = 2
HIRING_TITLE_SCORE: int = 3

BUDGET_REGEX: re.Pattern = re.compile(r"[\$£][\d,]+", re.IGNORECASE)
URGENCY_WORDS: list[str] = [
    "asap",
    "urgent",
    "urgently",
    "immediately",
    "right away",
    "as soon as possible",
]

# ---------------------------------------------------------------------------
# Thresholds
# ---------------------------------------------------------------------------
MIN_SCORE_TO_INCLUDE: int = 3
MAX_POST_AGE_HOURS: int = 10
MAX_RESULTS_PER_QUERY: int = 25
SEEN_IDS_LIMIT: int = 10_000

# ---------------------------------------------------------------------------
# CSV schema
# ---------------------------------------------------------------------------
CSV_COLUMNS: list[str] = [
    "post_id",
    "title",
    "body",
    "author",
    "subreddit",
    "url",
    "score",
    "keywords",
    "posted_ago",
    "created_utc",
    "found_at",
]

# ---------------------------------------------------------------------------
# Email
# ---------------------------------------------------------------------------
EMAIL_SUBJECT_WITH_LEADS: str = "\U0001f3af {count} New Reddit Lead(s) | {time} IST"
EMAIL_SUBJECT_NO_LEADS: str = "\U0001f4ed No New Leads | {time} IST — Reddit Client Finder"
EMAIL_SUBJECT_ERROR: str = "\U0001f6a8 Reddit Client Finder — Script Error"

# Score badge colours (inline CSS hex)
SCORE_COLOR_HIGH: str = "#27ae60"    # green  — score >= 7
SCORE_COLOR_MEDIUM: str = "#f39c12"  # yellow — score 4-6
SCORE_COLOR_LOW: str = "#e67e22"     # orange — score 3

# ---------------------------------------------------------------------------
# PRAW
# ---------------------------------------------------------------------------
PRAW_TIMEOUT: int = 30
PRAW_USER_AGENT: str = "Reddit Client Finder v1.0 (github.com/client-finder)"

# ---------------------------------------------------------------------------
# Script limits
# ---------------------------------------------------------------------------
SCRIPT_MAX_SECONDS: int = 480  # 8 minutes hard limit via signal.alarm
