# ingestion/openai_enricher.py

import sys
import json
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any

from openai import OpenAI, RateLimitError
from sqlalchemy import select

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(PROJECT_ROOT))

from config.settings import OPENAI_API_KEY  # type: ignore
from database.setup_db import SessionLocal
from database.models import RawSignal, Skill, SkillSignal


SYSTEM_PROMPT = """
You are a labor market analyst.
Given a short text about jobs, technology, or skills, extract the most relevant skills.
Return a JSON array where each element has:
- name: the skill name (e.g. "Python", "Kubernetes", "Prompt Engineering")
- category: a broad category like "AI", "Cloud", "Data", "Software", "Finance", "Healthcare", "Law", or "Other".

DO NOT add explanations. Only output valid JSON.
Example:
[
  {"name": "Python", "category": "Data"},
  {"name": "Kubernetes", "category": "Cloud"}
]
"""


def get_client() -> OpenAI:
    if not OPENAI_API_KEY:
        raise RuntimeError(
            "OPENAI_API_KEY is not set. Add it to your .env and config.settings."
        )
    return OpenAI(api_key=OPENAI_API_KEY)


def fetch_unprocessed_raw_signals(limit: int = 20) -> List[RawSignal]:
    """
    Get raw signals that have no SkillSignal yet.
    """
    session = SessionLocal()
    try:
        # RawSignals that are not yet linked in SkillSignal
        subq = select(SkillSignal.raw_signal_id)
        q = (
            select(RawSignal)
            .where(~RawSignal.id.in_(subq))
            .order_by(RawSignal.created_at.desc())
            .limit(limit)
        )
        rows = session.execute(q).scalars().all()
        return rows
    finally:
        session.close()


def call_openai_for_skills(client, text: str) -> list[dict]:
    try:
        resp = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[...],
        )
        # parse resp
    except RateLimitError as e:
        print("[openai] Rate limit / insufficient quota, skipping this batch.")
        return []


def upsert_skill(session, name: str, category: str | None = None) -> Skill:
    name_clean = name.strip()
    if not name_clean:
        raise ValueError("Empty skill name")

    skill = session.execute(
        select(Skill).where(Skill.name.ilike(name_clean))
    ).scalar_one_or_none()

    if skill:
        # Update category if missing
        if not skill.category and category:
            skill.category = category
        return skill

    skill = Skill(name=name_clean, category=category or None)
    session.add(skill)
    session.flush()  # get id
    return skill


def process_batch(limit: int = 20):
    client = get_client()
    session = SessionLocal()
    processed = 0
    created_signals = 0

    try:
        raw_rows = fetch_unprocessed_raw_signals(limit=limit)
        print(f"[openai] Fetched {len(raw_rows)} raw signals with no skills")

        for raw in raw_rows:
            text = f"{raw.title}\n\n{raw.text or ''}"
            skills_data = call_openai_for_skills(client, text)
            if not skills_data:
                continue

            for item in skills_data:
                name = item.get("name") or ""
                category = item.get("category") or None
                if not name.strip():
                    continue

                try:
                    skill = upsert_skill(session, name, category)
                    ss = SkillSignal(
                        skill_id=skill.id,
                        raw_signal_id=raw.id,
                        weight=1.0,
                        timestamp=raw.created_at or datetime.utcnow(),
                    )
                    session.add(ss)
                    created_signals += 1
                except Exception:
                    session.rollback()
                    continue

            session.commit()
            processed += 1

    finally:
        session.close()

    print(f"[openai] Processed {processed} RawSignal rows, created {created_signals} SkillSignal rows")


if __name__ == "__main__":
    process_batch(limit=20)
