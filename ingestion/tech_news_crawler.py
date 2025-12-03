# ingestion/tech_news_crawler.py
import feedparser
from datetime import datetime

from database.setup_db import SessionLocal
from database.models import RawSignal

FEEDS = {
    "technology": [
        "https://techcrunch.com/feed/",
        "https://www.theverge.com/rss/index.xml",
    ],
    "ai": [
        "https://www.technologyreview.com/topic/artificial-intelligence/feed/",
    ],
}


def parse_date(entry):
    if getattr(entry, "published_parsed", None):
        return datetime(*entry.published_parsed[:6])
    return datetime.utcnow()


def fetch_news():
    session = SessionLocal()
    count = 0

    for industry, urls in FEEDS.items():
        for url in urls:
            print(f"[news] Fetching {url}")
            feed = feedparser.parse(url)
            for entry in feed.entries:
                external_id = entry.get("id") or entry.get("link")
                title = entry.get("title", "")
                text = entry.get("summary", "")
                link = entry.get("link", "")

                raw = RawSignal(
                    source="news",
                    external_id=external_id,
                    title=title,
                    text=text,
                    url=link,
                    industry=industry,
                    created_at=parse_date(entry),
                )
                try:
                    session.add(raw)
                    session.commit()
                    count += 1
                except Exception:
                    session.rollback()

    session.close()
    print(f"[news] Inserted {count} news signals")


if __name__ == "__main__":
    fetch_news()
