# curriculum/recommendations.py

from __future__ import annotations

from typing import List, Dict

from sqlalchemy.orm import Session

from database.setup_db import SessionLocal
from database.models import CurriculumItem, SkillCurriculumLink, Skill
from .gap_analysis import detect_gaps, SkillGap, update_window_label
from .skill_path_graph import compute_learning_path


def _get_session(session: Session | None = None) -> Session:
    return session or SessionLocal()


def _fetch_curriculum_for_skill(
    skill_id: int, session: Session
) -> List[CurriculumItem]:
    return (
        session.query(CurriculumItem)
        .join(SkillCurriculumLink, CurriculumItem.id == SkillCurriculumLink.curriculum_id)
        .filter(SkillCurriculumLink.skill_id == skill_id)
        .all()
    )


def generate_recommendations(
    top_n: int = 20,
    high_demand_threshold: float = 5.0,
    session: Session | None = None,
) -> List[Dict]:
    """
    High-level API:
    - Look at forecasted high-demand skills.
    - Identify gaps/imbalances.
    - For each, return:
        * skill info
        * gap type + priority
        * existing curriculum items (if any)
        * suggested learning path (prerequisites)
    """
    session = _get_session(session)

    gaps: list[SkillGap] = detect_gaps(
        high_demand_threshold=high_demand_threshold, session=session
    )

    recs: List[Dict] = []
    for g in gaps[:top_n]:
        items = _fetch_curriculum_for_skill(g.skill_id, session=session)
        learning_path = compute_learning_path(target_skill=g.skill_name)
        update_window = update_window_label(g.min_horizon)

        recs.append(
            {
                "skill_id": g.skill_id,
                "skill_name": g.skill_name,
                "category": g.category,
                "gap_type": g.gap_type,
                "priority": g.priority,
                "max_forecast_demand": g.max_demand,
                "min_horizon_months": g.min_horizon,
                "num_existing_items": g.num_items,
                "update_window": update_window,
                "existing_items": [
                    {
                        "id": c.id,
                        "title": c.title,
                        "provider": c.provider,
                        "url": c.url,
                        "difficulty": c.difficulty,
                    }
                    for c in items
                ],
                "learning_path": learning_path,
                "recommended_action": _build_recommended_action(
                    g, len(items), update_window
                ),
            }
        )

    return recs


def _build_recommended_action(
    gap: SkillGap, num_items: int, update_window: str
) -> str:
    if gap.gap_type == "missing":
        return (
            f"Create at least 1 core curriculum module for {gap.skill_name} "
            f"within {update_window} (priority={gap.priority})."
        )
    if gap.gap_type == "under_covered":
        needed = max(1, gap.num_items + 1)
        return (
            f"Add {needed - num_items} more modules for {gap.skill_name} "
            f"within {update_window} to cover rising demand (priority={gap.priority})."
        )
    if gap.gap_type == "over_covered":
        return (
            f"Review/prune existing modules for {gap.skill_name} within {update_window}; "
            f"demand is relatively low."
        )
    return ""
