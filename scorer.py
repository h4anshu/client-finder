"""Post scoring and filtering logic. Reads all constants from config; has no other dependencies."""
import logging

import config

logger = logging.getLogger(__name__)


def score_post(title: str, body: str) -> tuple[int, list[str]]:
    """Score a Reddit post for client-lead relevance.

    Returns (-1, []) when the post is from a developer advertising services.
    Otherwise returns (score, matched_label_list).
    """
    combined = (title + " " + body).lower()

    # Step 1 — Exclude developer-offering posts immediately (no further checks needed)
    for keyword in config.EXCLUDE_KEYWORDS:
        if keyword.lower() in combined:
            logger.debug("Post excluded by keyword: %r", keyword)
            return -1, []

    score = 0
    matches: list[str] = []
    seen: set[str] = set()  # prevent double-counting the same keyword string

    # Step 2 — High-value keywords (+3 each)
    for keyword in config.HIGH_VALUE_KEYWORDS:
        kw_lower = keyword.lower()
        if kw_lower not in seen and kw_lower in combined:
            score += config.HIGH_VALUE_SCORE
            matches.append(f"\U0001f525 {keyword}")
            seen.add(kw_lower)

    # Step 3 — Medium keywords (+1 each)
    for keyword in config.MEDIUM_KEYWORDS:
        kw_lower = keyword.lower()
        if kw_lower not in seen and kw_lower in combined:
            score += config.MEDIUM_SCORE
            matches.append(f"\U0001f50d {keyword}")
            seen.add(kw_lower)

    # Step 4 — Budget mention (+2)
    if config.BUDGET_REGEX.search(combined):
        score += config.BUDGET_SCORE
        matches.append("\U0001f4b0 Budget mentioned")

    # Step 5 — Urgency words (+1)
    if any(word in combined for word in config.URGENCY_WORDS):
        score += config.URGENCY_SCORE
        matches.append("⚡ Urgency")

    # Step 6 — [HIRING] at the start of the title (+3)
    if title.strip().lower().startswith("[hiring]"):
        score += config.HIRING_TITLE_SCORE
        matches.append("\U0001f4e2 [HIRING] title")

    return score, matches
