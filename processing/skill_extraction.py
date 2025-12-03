# processing/skill_extraction.py

from __future__ import annotations

import logging
from datetime import datetime

from sqlalchemy.orm import Session
from sqlalchemy import func

from database.setup_db import SessionLocal
from database.models import RawSignal, Skill, SkillSignal

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("skills")


# --- simple heuristic skill extractor (no OpenAI) ---

KEYWORD_TO_CATEGORY = {
    "python": "data",
    "pandas": "data",
    "sql": "data",
    "spark": "data",
    "hadoop": "data",
    "dbt": "data",
    "ml": "ai",
    "machine learning": "ai",
    "deep learning": "ai",
    "llm": "ai",
    "rag": "ai",
    "tensorflow": "ai",
    "pytorch": "ai",
    "aws": "cloud",
    "gcp": "cloud",
    "azure": "cloud",
    "kubernetes": "cloud",
    "docker": "cloud",
    "terraform": "cloud",
    "javascript": "software",
    "react": "software",
    "node": "software",
    "java": "software",
    "spring": "software",
    "c#": "software",
    "fintech": "finance",
    "quant": "finance",
    "trading": "finance",
    "healthcare": "healthcare",
    "hl7": "healthcare",
    "fhir": "healthcare",
    "hipaa": "healthcare",
    "legal": "law",
    "compliance": "law",
    "gdpr": "law",
}


def extract_skills_from_text(text: str) -> list[tuple[str, str | None]]:
    """
    Very simple keyword-based extractor.
    Returns list of (skill_name, category).
    """
    if not text:
        return []

    t = text.lower()
    found: dict[str, str | None] = {}

    for kw, cat in KEYWORD_TO_CATEGORY.items():
        if kw in t:
            found[kw] = cat

    # You can extend this later with regexes, etc.
    return [(name, cat) for name, cat in found.items()]


def get_or_create_skill(session: Session, name: str, category: str | None):
    skill = session.query(Skill).filter(func.lower(Skill.name) == name.lower()).one_or_none()
    if skill:
        # Update category if empty
        if not skill.category and category:
            skill.category = category
        return skill

    skill = Skill(name=name, category=category or "other", description=None)
    session.add(skill)
    session.flush()  # so skill.id is available
    return skill


def process_batch(batch_size: int = 500) -> int:
    session: Session = SessionLocal()
    total_created = 0

    try:
        rows = (
            session.query(RawSignal)
            .outerjoin(SkillSignal, SkillSignal.raw_signal_id == RawSignal.id)
            .filter(SkillSignal.id.is_(None))
            .order_by(RawSignal.created_at.desc())
            .limit(batch_size)
            .all()
        )

        if not rows:
            logger.info("No unprocessed raw_signals found; exiting.")
            return 0

        logger.info("Processing %d raw_signals", len(rows))

        for raw in rows:
            text = (raw.title or "") + "\n" + (raw.text or "")
            skills = extract_skills_from_text(text)

            if not skills:
                continue

            for skill_name, category in skills:
                skill_obj = get_or_create_skill(session, skill_name, category)
                ss = SkillSignal(
                    skill_id=skill_obj.id,
                    raw_signal_id=raw.id,
                    weight=1.0,
                    timestamp=raw.created_at or datetime.utcnow(),
                )
                session.add(ss)
                total_created += 1

        session.commit()
        logger.info("Committed batch, created %d SkillSignal rows.", total_created)
        return total_created

    except Exception:
        session.rollback()
        logger.exception("Error during skill extraction; rolled back.")
        raise
    finally:
        session.close()

    


if __name__ == "__main__":
    created = process_batch(batch_size=200)
    logger.info("Finished skill extraction; created %d SkillSignal rows.", created)
