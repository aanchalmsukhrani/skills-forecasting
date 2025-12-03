# agents/job_agent.py

import logging

from ingestion.job_board import fetch_job_ads

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("job_agent")


def run_job_agent():
    logger.info("Running job-board agent (Adzuna)…")
    inserted = fetch_job_ads(
        country="us",
        results_per_page=50,
        max_pages_per_query=2,  # adjust if you want more data
    )
    logger.info("Job agent finished, inserted %d new RawSignal rows.", inserted)


if __name__ == "__main__":
    run_job_agent()
