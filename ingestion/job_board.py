# ingestion/job_board.py

from __future__ import annotations

import logging
from datetime import datetime
from typing import Dict

import requests
from sqlalchemy.exc import IntegrityError

from config.settings import ADZUNA_APP_ID, ADZUNA_APP_KEY
from database.setup_db import SessionLocal
from database.models import RawSignal

logger = logging.getLogger("job_board")
logging.basicConfig(level=logging.INFO)

ADZUNA_BASE_URL = "https://api.adzuna.com/v1/api/jobs/{country}/search/{page}"

# Industry → query string
INDUSTRY_QUERIES: Dict[str, str] = {
    "technology": "software engineer OR developer",
    "cloud": "cloud engineer OR aws OR azure OR gcp",
    "ai": "machine learning engineer OR ai engineer OR data scientist",
    "data": "data engineer OR data analyst",
    "software": "backend engineer OR full stack engineer",
    "finance": "quant OR fintech OR risk analyst",
    "healthcare": "healthcare data OR health tech",
    "law": "legal tech OR compliance",
}


def _parse_created(created_str: str | None):
    if not created_str:
        return datetime.utcnow()
    try:
        # Adzuna uses ISO8601, often with Z
        return datetime.fromisoformat(created_str.replace("Z", "+00:00"))
    except Exception:
        return datetime.utcnow()


def fetch_job_ads(
    country: str = "us",
    results_per_page: int = 50,
    max_pages_per_query: int = 1,
) -> int:
    """
    Fetch job ads from Adzuna for each industry and store them as RawSignal rows.
    Returns number of RawSignal rows successfully inserted.
    """
    if not ADZUNA_APP_ID or not ADZUNA_APP_KEY:
        raise RuntimeError("ADZUNA_APP_ID / ADZUNA_APP_KEY are not set in .env")

    session = SessionLocal()
    inserted = 0

    try:
        for industry, query in INDUSTRY_QUERIES.items():
            logger.info("Fetching Adzuna jobs for industry=%s query=%s", industry, query)
            for page in range(1, max_pages_per_query + 1):
                url = ADZUNA_BASE_URL.format(country=country, page=page)
                params = {
                    "app_id": ADZUNA_APP_ID,
                    "app_key": ADZUNA_APP_KEY,
                    "what": query,
                    "results_per_page": results_per_page,
                    "sort_by": "date",
                    "content-type": "application/json",
                }

                resp = requests.get(url, params=params, timeout=15)
                if resp.status_code != 200:
                    logger.warning(
                        "Adzuna request failed (%s) for industry=%s page=%s: %s",
                        resp.status_code,
                        industry,
                        page,
                        resp.text[:200],
                    )
                    break

                data = resp.json()
                results = data.get("results", [])
                if not results:
                    logger.info("No more results for industry=%s page=%s", industry, page)
                    break

                logger.info("Got %d results for industry=%s page=%s", len(results), industry, page)

                for job in results:
                    external_id = str(job.get("id") or job.get("redirect_url"))
                    title = job.get("title") or ""
                    text = job.get("description") or ""
                    url_job = job.get("redirect_url") or ""
                    created_at = _parse_created(job.get("created"))

                    raw = RawSignal(
                        source="job_board",
                        external_id=external_id,
                        title=title,
                        text=text,
                        url=url_job,
                        industry=industry,
                        created_at=created_at,
                    )

                    try:
                        session.add(raw)
                        session.commit()
                        inserted += 1
                    except IntegrityError:
                        # already have this (source, external_id)
                        session.rollback()
                    except Exception:
                        session.rollback()
                        logger.exception("Error inserting job %s", external_id)

    finally:
        session.close()

    logger.info("Inserted %d job-board RawSignal rows", inserted)
    return inserted


if __name__ == "__main__":
    fetch_job_ads()
