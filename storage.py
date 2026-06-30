"""Persistence layer: seen post IDs (JSON) and leads history (CSV)."""
import csv
import json
import logging

import config

logger = logging.getLogger(__name__)


def load_seen_ids() -> set[str]:
    """Load previously-seen post IDs from JSON. Returns empty set on first run or corruption."""
    if not config.SEEN_IDS_FILE.exists():
        logger.info("seen_posts.json not found — starting fresh (first run).")
        return set()
    try:
        with open(config.SEEN_IDS_FILE, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        ids = set(data)
        logger.info("Loaded %d seen post IDs.", len(ids))
        return ids
    except (json.JSONDecodeError, ValueError) as exc:
        logger.warning("seen_posts.json is corrupted, resetting: %s", exc)
        return set()


def save_seen_ids(ids: set[str]) -> None:
    """Persist seen post IDs to JSON, capping at SEEN_IDS_LIMIT entries."""
    config.DATA_DIR.mkdir(exist_ok=True)
    # Sort for consistent git diffs; keep only the most recent SEEN_IDS_LIMIT entries.
    trimmed: list[str] = sorted(ids)[-config.SEEN_IDS_LIMIT :]
    with open(config.SEEN_IDS_FILE, "w", encoding="utf-8") as fh:
        json.dump(trimmed, fh, indent=None)
    logger.info("Saved %d seen post IDs.", len(trimmed))


def append_leads_to_csv(leads: list[dict]) -> None:
    """Append qualified leads to CSV. Writes header automatically on first run."""
    if not leads:
        return
    config.DATA_DIR.mkdir(exist_ok=True)
    write_header = not config.LEADS_CSV_FILE.exists()
    with open(config.LEADS_CSV_FILE, "a", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(
            fh, fieldnames=config.CSV_COLUMNS, extrasaction="ignore"
        )
        if write_header:
            writer.writeheader()
        for lead in leads:
            row = dict(lead)
            # Flatten the keywords list to a semicolon-separated string for CSV
            row["keywords"] = "; ".join(lead.get("keywords", []))
            writer.writerow(row)
    logger.info("Appended %d lead(s) to leads_log.csv.", len(leads))


def get_total_leads_count() -> int:
    """Return the total number of lead rows in the CSV. Returns 0 if the file is missing."""
    if not config.LEADS_CSV_FILE.exists():
        return 0
    try:
        with open(config.LEADS_CSV_FILE, "r", encoding="utf-8") as fh:
            reader = csv.reader(fh)
            next(reader, None)  # skip header row
            return sum(1 for _ in reader)
    except Exception as exc:
        logger.warning("Could not read leads count from CSV: %s", exc)
        return 0
