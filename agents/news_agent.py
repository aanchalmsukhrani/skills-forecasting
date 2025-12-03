# agents/news_agent.py

import argparse
import logging
import time

from ingestion.tech_news_crawler import fetch_news
from database.setup_db import SessionLocal
from database.models import RawSignal
from processing.skill_extraction import process_batch

logger = logging.getLogger("agent.news")


def run_cycle(extract_skills: bool = True) -> int:
    session = SessionLocal()
    try:
        before = session.query(RawSignal).filter_by(source="news").count()
    finally:
        session.close()

    logger.info("[news-agent] RawSignal count before: %d", before)

    fetch_news()

    session = SessionLocal()
    try:
        after = session.query(RawSignal).filter_by(source="news").count()
    finally:
        session.close()

    new_rows = after - before
    logger.info("[news-agent] RawSignal count after: %d (Δ = %d)", after, new_rows)

    if new_rows < 0:
        logger.warning("[news-agent] RawSignal count decreased! Check DB integrity.")
    elif new_rows == 0:
        logger.warning("[news-agent] No new news signals this cycle.")
    elif new_rows > 1000:
        logger.warning("[news-agent] Large spike in news signals: %d", new_rows)

    if extract_skills:
        created = process_batch(batch_size=200)
        logger.info("[news-agent] Skill extraction created %d SkillSignal rows.", created)

    return new_rows


def main():
    parser = argparse.ArgumentParser(description="Tech news monitoring agent")
    parser.add_argument("--loop", action="store_true", help="Run continuously.")
    parser.add_argument(
        "--interval-minutes",
        type=int,
        default=120,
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
        "[news-agent] Starting loop with interval=%d minutes.",
        args.interval_minutes,
    )

    while True:
        start = time.time()
        try:
            run_cycle(extract_skills=not args.no_skill_extraction)
        except Exception:
            logger.exception("[news-agent] Error during cycle.")
        elapsed = time.time() - start
        sleep_for = max(0, args.interval_minutes * 60 - elapsed)
        logger.info("[news-agent] Sleeping for %.1f seconds.", sleep_for)
        time.sleep(sleep_for)


if __name__ == "__main__":
    main()
