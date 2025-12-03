# curriculum/load_curriculum.py

import csv
from pathlib import Path
from typing import Optional

from sqlalchemy import func
from sqlalchemy.orm import Session

from database.setup_db import SessionLocal
from database.models import Skill, CurriculumItem, SkillCurriculumLink

# Where your CSV lives
CSV_PATH = Path(__file__).resolve().parent / "curriculum.csv"


TAG_TO_CATEGORY = {
    "marketing": "ai for business",
    "content": "ai for business",
    "campaigns": "ai for business",
    "generative ai": "ai",
    "genai literacy": "ai",
    "decision making": "ai",
    "collaboration": "ai",
    "strategy": "ai",
    "responsible ai": "ai ethics",
    "ethics": "ai ethics",
    "governance": "ai ethics",
    "policy": "ai ethics",
    "workplace": "productivity",
    "productivity": "productivity",
    "automation": "automation",
    "ai fundamentals": "ai",
    "quick start": "ai",
    "basics": "ai",
    "prompt engineering": "ai",
    "llm": "ai",
    "workflows": "ai",
    "data analysis": "data",
    "visualization": "data",
    "ai tools": "data",
    "python": "software",
    "education": "education",
    "teaching": "education",
    "lesson planning": "education",
    "data wrangling": "data",
    "analysis": "data",
}


def get_or_create_skill(session: Session, name: str, category: Optional[str]) -> Skill:
    """Look up a Skill by name (case-insensitive), create if missing."""
    name = name.strip()
    if not name:
        raise ValueError("Empty skill name")

    skill = (
        session.query(Skill)
        .filter(func.lower(Skill.name) == name.lower())
        .one_or_none()
    )

    if skill:
        # If category was missing before, fill it in
        if not skill.category and category:
            skill.category = category
        return skill

    skill = Skill(
        name=name,
        category=category or "other",
        description=None,
    )
    session.add(skill)
    session.flush()  # assign id
    return skill


def infer_category_from_tag(tag: str) -> str:
    tag_l = tag.strip().lower()
    return TAG_TO_CATEGORY.get(tag_l, "other")


def load_curriculum():
    if not CSV_PATH.exists():
        raise FileNotFoundError(f"curriculum CSV not found at {CSV_PATH}")

    session: Session = SessionLocal()
    created_items = 0
    created_links = 0

    try:
        with CSV_PATH.open("r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                title = row["title"].strip()
                provider = row.get("provider", "GenAIx").strip()
                difficulty = row.get("difficulty", "").strip()
                hours = float(row.get("hours", 0) or 0)
                url = row.get("url", "").strip()
                tags_raw = row.get("tags", "")

                # Check if curriculum item already exists
                item = (
                    session.query(CurriculumItem)
                    .filter(
                        func.lower(CurriculumItem.title) == title.lower(),
                        CurriculumItem.provider == provider,
                    )
                    .one_or_none()
                )

                if not item:
                    item = CurriculumItem(
                        title=title,
                        provider=provider,
                        url=url,
                        difficulty=difficulty or "Unknown",
                    )
                    session.add(item)
                    session.flush()
                    created_items += 1

                # Map tags -> skills
                tags = [t.strip() for t in tags_raw.split(";") if t.strip()]
                for tag in tags:
                    category = infer_category_from_tag(tag)
                    skill = get_or_create_skill(session, tag, category)

                    # Check if link already exists
                    existing_link = (
                        session.query(SkillCurriculumLink)
                        .filter(
                            SkillCurriculumLink.skill_id == skill.id,
                            SkillCurriculumLink.curriculum_id == item.id,
                        )
                        .one_or_none()
                    )
                    if existing_link:
                        continue

                    link = SkillCurriculumLink(
                        skill_id=skill.id,
                        curriculum_id=item.id,
                    )
                    session.add(link)
                    created_links += 1

        session.commit()
        print(
            f"[curriculum] Loaded {created_items} curriculum items, "
            f"created {created_links} skill-curriculum links."
        )
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


if __name__ == "__main__":
    load_curriculum()
