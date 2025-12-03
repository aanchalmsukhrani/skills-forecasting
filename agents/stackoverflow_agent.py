# agents/stackoverflow_agent.py

import logging
import time

from ingestion.stackoverflow_activity import ingest_stackoverflow

logger = logging.getLogger("stackoverflow_agent")
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
)

def run_once(max_pages: int = 1):
    """
    Run a single StackOverflow ingestion pass.
    """
    logger.info("Starting StackOverflow ingestion (max_pages=%d)", max_pages)
    try:
        ingest_stackoverflow(max_pages=max_pages)
        logger.info("Finished StackOverflow ingestion.")
    except Exception:
        logger.exception("StackOverflow ingestion failed.")


def run_daemon(interval_minutes: int = 60, max_pages: int = 1):
    """
    Run StackOverflow ingestion in a simple loop.
    This turns it into a 'monitoring agent' you can keep running or schedule with systemd/forever/pm2, etc.
    """
    logger.info(
        "Starting StackOverflow agent loop: interval=%d min, max_pages=%d",
        interval_minutes,
        max_pages,
    )
    try:
        while True:
            run_once(max_pages=max_pages)
            logger.info("Sleeping for %d minutes", interval_minutes)
            time.sleep(interval_minutes * 60)
    except KeyboardInterrupt:
        logger.info("StackOverflow agent stopped via keyboard interrupt.")


if __name__ == "__main__":
    # For now, just run one ingestion pass.
    # Later, if you want continuous monitoring, switch to:
    #   run_daemon(interval_minutes=60, max_pages=1)
    run_once(max_pages=1)
