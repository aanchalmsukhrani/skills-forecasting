# processing/taxonomy_mapping.py

"""
Assign categories to Skill based on simple name patterns.

Categories:
- ai
- data
- cloud
- software
- finance
- healthcare
- law
"""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(PROJECT_ROOT))

from database.setup_db import SessionLocal  # type: ignore
from database.models import Skill  # type: ignore


CATEGORY_RULES = [
    # AI
    ("machine learning", "ai"),
    ("deep learning", "ai"),
    ("llm", "ai"),
    ("generative ai", "ai"),
    ("genai", "ai"),

    # Data
    ("data science", "data"),
    ("data scientist", "data"),
    ("data engineering", "data"),
    ("data engineer", "data"),
    ("analytics", "data"),
    ("sql", "data"),
    ("pandas", "data"),
    ("numpy", "data"),
    ("spark", "data"),
    ("hadoop", "data"),

    # Cloud / DevOps
    ("aws", "cloud"),
    ("azure", "cloud"),
    ("gcp", "cloud"),
    ("google cloud", "cloud"),
    ("kubernetes", "cloud"),
    ("docker", "cloud"),
    ("terraform", "cloud"),
    ("devops", "cloud"),

    # Software
    ("python", "software"),
    ("java", "software"),
    ("javascript", "software"),
    ("typescript", "software"),
    ("react", "software"),
    ("node.js", "software"),
    ("nodejs", "software"),
    ("spring boot", "software"),
    ("microservices", "software"),

    # Finance
    ("fintech", "finance"),
    ("quantitative finance", "finance"),
    ("algorithmic trading", "finance"),

    # Healthcare
    ("healthcare", "healthcare"),
    ("ehr", "healthcare"),
    ("hipaa", "healthcare"),

    # Law
    ("legal tech", "law"),
    ("regtech", "law"),
]


def assign_category(name: str) -> str | None:
    n = name.lower()
    for pattern, category in CATEGORY_RULES:
        if pattern in n:
            return category
    return None


def main():
    session = SessionLocal()
    skills = session.query(Skill).all()

    updated = 0
    for s in skills:
        # Only set if empty
        if s.category:
            continue

        cat = assign_category(s.name)
        if cat:
            s.category = cat
            updated += 1

    session.commit()
    session.close()
    print(f"[taxonomy] Updated categories for {updated} skills.")


if __name__ == "__main__":
    main()
