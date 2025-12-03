# ingestion/stackoverflow_activity.py

import sys
from datetime import datetime
from pathlib import Path

import requests

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(PROJECT_ROOT))

from config.settings import STACKEXCHANGE_KEY  # type: ignore
from database.setup_db import SessionLocal
from database.models import RawSignal

BASE_URL = "https://api.stackexchange.com/2.3/questions"

# Map industries to tags we care about
STACK_TAGS = {
    "ai": ["machine-learning", "deep-learning", "nlp", "artificial-intelligence"],
    "data": ["pandas", "dataframe", "sql", "bigdata"],
    "cloud": ["aws", "azure", "google-cloud-platform", "kubernetes", "docker"],
    "software": ["python", "java", "javascript", "reactjs", "spring-boot"],
    "technology": ["distributed-system", "microservices", "api"],
    "finance": ["algorithmic-trading", "finance", "quant"],
    "healthcare": ["healthcare", "medical", "hl7"],
    "law": ["legal", "compliance"],
}


def fetch_questions(tag: str, page: int = 1, pagesize: int = 50):
    if not STACKEXCHANGE_KEY:
        raise RuntimeError(
            "STACKEXCHANGE_KEY is not set. Add it to your .env and config.settings."
        )

    params = {
        "order": "desc",
        "sort": "activity",
        "tagged": tag,
        "site": "stackoverflow",
        "pagesize": pagesize,
        "page": page,
        "key": STACKEXCHANGE_KEY,
    }

    print(f"[so] Fetching tag='{tag}', page={page}")
    resp = requests.get(BASE_URL, params=params, timeout=15)
    resp.raise_for_status()
    return resp.json()


def ingest_stackoverflow(max_pages: int = 1):
    session = SessionLocal()
    inserted = 0

    try:
        for industry, tags in STACK_TAGS.items():
            for tag in tags:
                for page in range(1, max_pages + 1):
                    try:
                        data = fetch_questions(tag, page=page)
                    except requests.HTTPError as e:
                        print(f"[so] HTTP error for tag='{tag}' page {page}: {e}")
                        break

                    items = data.get("items", [])
                    if not items:
                        break

                    for q in items:
                        external_id = str(q.get("question_id"))
                        title = q.get("title", "")
                        # StackExchange "body" requires a special filter; for now we use title + tags as text
                        tags_joined = ", ".join(q.get("tags", []))
                        text = f"{title}\nTags: {tags_joined}"
                        link = q.get("link", "")

                        created_at = datetime.fromtimestamp(q.get("creation_date", datetime.utcnow().timestamp()))

                        raw = RawSignal(
                            source="stackoverflow",
                            external_id=external_id,
                            title=title,
                            text=text,
                            url=link,
                            industry=industry,
                            created_at=created_at,
                        )

                        try:
                            session.add(raw)
                            session.commit()
                            inserted += 1
                        except Exception:
                            session.rollback()
                            # Likely duplicate on (source, external_id)
    finally:
        session.close()

    print(f"[so] Inserted {inserted} StackOverflow signals into raw_signals")


if __name__ == "__main__":
    ingest_stackoverflow()
