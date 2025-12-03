import praw
from datetime import datetime
from config.settings import (
    REDDIT_CLIENT_ID,
    REDDIT_CLIENT_SECRET,
    REDDIT_USER_AGENT,
)
from database.setup_db import SessionLocal
from database.models import RawSignal

SUBREDDITS = {
    "ai": ["MachineLearning", "ArtificialInteligence", "LocalLLaMA"],
    "data": ["datascience", "dataengineering", "learnpython"],
    "cloud": ["aws", "azure", "devops"],
    "software": ["programming", "cscareerquestions"],
    "finance": ["quant", "wallstreetbets"],
    "healthcare": ["healthIT"],
    "law": ["legaladvice", "law"],
}

def fetch_reddit():
    reddit = praw.Reddit(
        client_id=REDDIT_CLIENT_ID,
        client_secret=REDDIT_CLIENT_SECRET,
        user_agent=REDDIT_USER_AGENT,
    )

    session = SessionLocal()
    count = 0

    for industry, subs in SUBREDDITS.items():
        for sub in subs:
            subreddit = reddit.subreddit(sub)
            for post in subreddit.hot(limit=50):
                external_id = post.id
                title = post.title
                text = post.selftext or ""
                url = f"https://reddit.com{post.permalink}"

                raw = RawSignal(
                    source="reddit",
                    external_id=external_id,
                    title=title,
                    text=text,
                    url=url,
                    industry=industry,
                    created_at=datetime.fromtimestamp(post.created_utc),
                )
                try:
                    session.add(raw)
                    session.commit()
                    count += 1
                except Exception:
                    session.rollback()

    session.close()
    print(f"Inserted {count} reddit signals")

if __name__ == "__main__":
    fetch_reddit()
