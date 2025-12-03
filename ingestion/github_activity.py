# ingestion/github_activity.py
from __future__ import annotations

import sys
import json
from datetime import datetime, timedelta
from pathlib import Path

from github import Github, Auth, GithubException

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(PROJECT_ROOT))

from config.settings import GITHUB_TOKEN  # noqa: E402
from database.setup_db import SessionLocal  # noqa: E402
from database.models import RawSignal  # noqa: E402


def get_github_client() -> Github:
    if not GITHUB_TOKEN:
        raise RuntimeError("GITHUB_TOKEN is not set in .env")
    auth = Auth.Token(GITHUB_TOKEN)
    return Github(auth=auth)


QUERIES = {
    "ai": ["topic:machine-learning", "topic:deep-learning", "topic:llm", "topic:genai"],
    "data": ["topic:data-engineering", "topic:data-science"],
    "cloud": ["topic:aws", "topic:azure", "topic:gcp", "topic:kubernetes"],
    "software": [
        "topic:backend language:Python",
        "topic:backend language:Java",
        "topic:frontend language:JavaScript",
    ],
    "finance": ["topic:fintech", "topic:quantitative-finance"],
    "healthcare": ["topic:healthcare", "topic:health-data"],
    "law": ["topic:legal-tech", "topic:regtech"],
}


def fetch_github_signals(max_repos_per_query: int = 30) -> None:
    client = get_github_client()
    session = SessionLocal()

    since_date = (datetime.utcnow() - timedelta(days=365)).strftime("%Y-%m-%d")

    total_inserted = 0

    for industry, query_list in QUERIES.items():
        for q in query_list:
            full_query = f"{q} created:>={since_date}"
            print(f"[github] Searching: {full_query}")
            try:
                result = client.search_repositories(
                    query=full_query, sort="stars", order="desc"
                )
                for repo in result[:max_repos_per_query]:
                    external_id = str(repo.id)
                    raw = RawSignal(
                        source="github",
                        external_id=external_id,
                        title=repo.full_name,
                        text=repo.description or "",
                        url=repo.html_url,
                        industry=industry,
                        created_at=repo.created_at or datetime.utcnow(),
                    )
                    try:
                        session.add(raw)
                        session.commit()
                        total_inserted += 1
                    except Exception:
                        session.rollback()
            except GithubException as e:
                print(f"[github] Error for query {full_query}: {e}")
                continue

    session.close()
    print(f"[github] Inserted {total_inserted} GitHub signals into DB")


if __name__ == "__main__":
    fetch_github_signals()
