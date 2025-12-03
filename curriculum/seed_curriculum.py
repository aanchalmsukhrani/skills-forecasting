# curriculum/seed_curriculum.py

from __future__ import annotations

import csv
from pathlib import Path

from sqlalchemy import func

from database.setup_db import SessionLocal
from database.models import CurriculumItem, Skill, SkillCurriculumLink

CURR_FILE = Path(__file__).resolve().parent / "curriculum.csv"

# crude keyword → skill name mapping for auto-linking
KEYWORD_TO_SKILL = {
    "marketing": "Marketing AI",
    "generative ai": "Generative AI",
    "prompt": "Prompt Engineering",
    "wrangling": "Data Analysis",
    "data analysis": "Data Analysis",
    "visualization": "Data Visualization",
    "python": "Python",
    "responsible ai": "Responsible AI",
}


def main() -> None:
    session = SessionLocal()
    created_items = 0
    created_links = 0

    with CURR_FILE.open() as f:
        reader = csv.DictReader(f)
        for row in reader:
            title = row["title"].strip()

            item = (
                session.query(CurriculumItem)
                .filter(CurriculumItem.title == title)
                .one_or_none()
            )
            if not item:
                item = CurriculumItem(
                    title=title,
                    provider=row.get("provider", "GenAIx"),
                    difficulty=row.get("difficulty"),
                    url="https://genaix.org/courses",
                )
                session.add(item)
                session.flush()
                created_items += 1

            text = (title + " " + row.get("tags", "")).lower()

            for kw, skill_name in KEYWORD_TO_SKILL.items():
                if kw in text:
                    skill = (
                        session.query(Skill)
                        .filter(func.lower(Skill.name) == skill_name.lower())
                        .one_or_none()
                    )
                    if not skill:
                        continue

                    exists = (
                        session.query(SkillCurriculumLink)
                        .filter(
                            SkillCurriculumLink.skill_id == skill.id,
                            SkillCurriculumLink.curriculum_id == item.id,
                        )
                        .count()
                    )
                    if exists:
                        continue

                    link = SkillCurriculumLink(
                        skill_id=skill.id,
                        curriculum_id=item.id,
                    )
                    session.add(link)
                    created_links += 1

    session.commit()
    session.close()
    print(
        f"Created {created_items} curriculum items, "
        f"created {created_links} skill↔curriculum links."
    )


if __name__ == "__main__":
    main()
