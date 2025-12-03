# agents/github_agent.py

import argparse
import logging
import time

from ingestion.github_activity import fetch_github_signals
from database.setup_db import SessionLocal
from database.models import RawSignal
from processing.skill_extraction import process_batch

logger = logging.getLogger("agent.github")


def run_cycle(extract_skills: bool = True) -> int:
    """Run one GitHub ingestion + optional skill extraction cycle.

    Returns number of new RawSignal rows inserted in this cycle.
    """
    session = SessionLocal()
    try:
        before = session.query(RawSignal).filter_by(source="github").count()
    finally:
        session.close()

    logger.info("[github-agent] RawSignal count before: %d", before)

    # 1) Ingest GitHub repos
    fetch_github_signals()

    # 2) Count again
    session = SessionLocal()
    try:
        after = session.query(RawSignal).filter_by(source="github").count()
    finally:
        session.close()

    new_rows = after - before
    logger.info("[github-agent] RawSignal count after: %d (Δ = %d)", after, new_rows)

    # Simple anomaly warnings
    if new_rows < 0:
        logger.warning("[github-agent] RawSignal count decreased! Check DB integrity.")
    elif new_rows == 0:
        logger.warning("[github-agent] No new GitHub signals this cycle.")
    elif new_rows > 1000:
        logger.warning("[github-agent] Large spike in GitHub signals: %d", new_rows)

    # 3) Optionally run skill extraction on newly ingested signals
    if extract_skills:
        created = process_batch(batch_size=200)
        logger.info("[github-agent] Skill extraction created %d SkillSignal rows.", created)

    return new_rows


def main():
    parser = argparse.ArgumentParser(description="GitHub monitoring agent")
    parser.add_argument(
        "--loop",
        action="store_true",
        help="Run continuously instead of once.",
    )
    parser.add_argument(
        "--interval-minutes",
        type=int,
        default=60,
        help="Minutes to sleep between cycles when --loop is used.",
    )
    parser.add_argument(
        "--no-skill-extraction",
        action="store_true",
        help="Do not run processing.skill_extraction after ingest.",
    )
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO)

    if not args.loop:
        run_cycle(extract_skills=not args.no_skill_extraction)
        return

    logger.info(
        "[github-agent] Starting loop with interval=%d minutes.",
        args.interval_minutes,
    )

    while True:
        start = time.time()
        try:
            run_cycle(extract_skills=not args.no_skill_extraction)
        except Exception:
            logger.exception("[github-agent] Error during cycle.")

        elapsed = time.time() - start
        sleep_for = max(0, args.interval_minutes * 60 - elapsed)
        logger.info("[github-agent] Sleeping for %.1f seconds.", sleep_for)
        time.sleep(sleep_for)


if __name__ == "__main__":
    main()
