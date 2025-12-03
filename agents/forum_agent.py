# agents/forum_agent.py

import argparse
import logging
import time

from database.setup_db import SessionLocal
from database.models import RawSignal
from processing.skill_extraction import process_batch

logger = logging.getLogger("agent.forums")

# Import Reddit ingestion if available
try:
    from ingestion.reddit_forums import fetch_reddit
except ImportError:  # you can add other forum ingestion modules later
    fetch_reddit = None
    logger.warning("ingestion.reddit_forums not available; Reddit ingestion disabled.")


def run_cycle(extract_skills: bool = True) -> int:
    if fetch_reddit is None:
        logger.warning("[forum-agent] No forum ingestion functions configured. Exiting cycle.")
        return 0

    session = SessionLocal()
    try:
        before = session.query(RawSignal).filter_by(source="reddit").count()
    finally:
        session.close()

    logger.info("[forum-agent] RawSignal count before (reddit): %d", before)

    fetch_reddit()

    session = SessionLocal()
    try:
        after = session.query(RawSignal).filter_by(source="reddit").count()
    finally:
        session.close()

    new_rows = after - before
    logger.info("[forum-agent] RawSignal count after (reddit): %d (Δ = %d)", after, new_rows)

    if new_rows < 0:
        logger.warning("[forum-agent] RawSignal count decreased! Check DB integrity.")
    elif new_rows == 0:
        logger.warning("[forum-agent] No new forum signals this cycle.")
    elif new_rows > 1000:
        logger.warning("[forum-agent] Large spike in forum signals: %d", new_rows)

    if extract_skills:
        created = process_batch(batch_size=200)
        logger.info("[forum-agent] Skill extraction created %d SkillSignal rows.", created)

    return new_rows


def main():
    parser = argparse.ArgumentParser(description="Forums (Reddit etc.) monitoring agent")
    parser.add_argument("--loop", action="store_true", help="Run continuously.")
    parser.add_argument(
        "--interval-minutes",
        type=int,
        default=180,
        help="Minutes between cycles when looping.",
    )
    parser.add_argument(
        "--no-skill-extraction",
        action="store_true",
        help="Skip skill extraction after ingest.",
    )
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO)

    if not args.loop:
        run_cycle(extract_skills=not args.no_skill_extraction)
        return

    logger.info(
        "[forum-agent] Starting loop with interval=%d minutes.",
        args.interval_minutes,
    )

    while True:
        start = time.time()
        try:
            run_cycle(extract_skills=not args.no_skill_extraction)
        except Exception:
            logger.exception("[forum-agent] Error during cycle.")
        elapsed = time.time() - start
        sleep_for = max(0, args.interval_minutes * 60 - elapsed)
        logger.info("[forum-agent] Sleeping for %.1f seconds.", sleep_for)
        time.sleep(sleep_for)


if __name__ == "__main__":
    main()
