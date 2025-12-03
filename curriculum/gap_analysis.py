# curriculum/gap_analysis.py

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import List, Dict, Any

from sqlalchemy import select, func
from sqlalchemy.orm import Session

from database.setup_db import SessionLocal
from database.models import Skill, SkillForecast, SkillCurriculumLink

logger = logging.getLogger("curriculum.gaps")
logging.basicConfig(level=logging.INFO)

# Tune these if you want:
DEMAND_THRESHOLD = 5.0          # treat skills above this as "high demand"
OVERINVEST_THRESHOLD = 0.5      # low demand but with curriculum => over-invested


@dataclass
class SkillGap:
    skill_id: int
    skill_name: str
    category: str
    max_demand: float
    min_horizon: int | None
    num_items: int
    gap_type: str              # "missing", "under_covered", "over_covered"
    priority: float            # higher => address sooner


def update_window_label(min_horizon: int | None) -> str:
    """
    Convert the minimum forecast horizon into a plain-language timing window.
    """
    if min_horizon is None:
        return "9-12m"
    if min_horizon <= 6:
        return "0-6m"
    if min_horizon <= 9:
        return "6-9m"
    return "9-12m"


def detect_gaps(
    high_demand_threshold: float = DEMAND_THRESHOLD,
    overinvest_threshold: float = OVERINVEST_THRESHOLD,
    session: Session | None = None,
) -> List[SkillGap]:
    """
    Identify curriculum gaps with richer metadata for recommendations.
    """
    own_session = session is None
    session = session or SessionLocal()

    try:
        stmt = (
            select(
                Skill.id.label("skill_id"),
                Skill.name.label("skill_name"),
                Skill.category.label("category"),
                func.coalesce(func.max(SkillForecast.predicted_demand), 0.0).label(
                    "max_demand"
                ),
                func.coalesce(func.min(SkillForecast.horizon_months), 999).label(
                    "min_horizon"
                ),
                func.count(func.distinct(SkillCurriculumLink.curriculum_id)).label(
                    "num_items"
                ),
            )
            .outerjoin(SkillForecast, Skill.id == SkillForecast.skill_id)
            .outerjoin(SkillCurriculumLink, Skill.id == SkillCurriculumLink.skill_id)
            .group_by(Skill.id, Skill.name, Skill.category)
        )

        rows = session.execute(stmt).all()
        logger.info("Fetched %d skills for gap detection", len(rows))

        gaps: list[SkillGap] = []

        for r in rows:
            max_demand = float(r.max_demand or 0.0)
            num_items = int(r.num_items or 0)
            min_horizon = (
                None if r.min_horizon is None or r.min_horizon == 999 else int(r.min_horizon)
            )

            # Skip skills without any forecast signal
            if max_demand <= 0.0:
                continue

            gap_type: str | None = None
            priority = max_demand

            # No curriculum and high demand → must create content
            if num_items == 0 and max_demand >= high_demand_threshold:
                gap_type = "missing"

            # Some coverage but still high demand → add more content
            elif num_items <= 1 and max_demand >= high_demand_threshold:
                gap_type = "under_covered"
                priority = max_demand / max(num_items, 1)

            # Lots of curriculum but very low demand → prune/review
            elif num_items > 0 and max_demand <= overinvest_threshold:
                gap_type = "over_covered"
                priority = max(overinvest_threshold - max_demand, 0.0)

            if gap_type:
                gaps.append(
                    SkillGap(
                        skill_id=r.skill_id,
                        skill_name=r.skill_name,
                        category=r.category,
                        max_demand=max_demand,
                        min_horizon=min_horizon,
                        num_items=num_items,
                        gap_type=gap_type,
                        priority=priority,
                    )
                )

        gaps.sort(key=lambda g: g.priority, reverse=True)
        logger.info("Identified %d curriculum gaps/imbalances", len(gaps))
        return gaps
    finally:
        if own_session:
            session.close()


def _gap_to_dict(
    gap: SkillGap,
    high_demand_threshold: float = DEMAND_THRESHOLD,
    overinvest_threshold: float = OVERINVEST_THRESHOLD,
) -> Dict[str, Any]:
    window = update_window_label(gap.min_horizon)

    if gap.gap_type == "missing":
        action = f"Create 1-2 core modules within {window} to meet demand {gap.max_demand:.1f}."
        trigger = f"Demand {gap.max_demand:.1f} >= {high_demand_threshold} with 0 items."
    elif gap.gap_type == "under_covered":
        target = max(2, gap.num_items + 1)
        needed = max(target - gap.num_items, 1)
        action = f"Add {needed} module(s) within {window} to catch rising demand."
        trigger = (
            f"Demand {gap.max_demand:.1f} >= {high_demand_threshold} with "
            f"{gap.num_items} item(s) in catalog."
        )
    else:  # over_covered
        action = f"Audit/prune modules within {window}; demand is low."
        trigger = f"Demand {gap.max_demand:.1f} <= {overinvest_threshold} with curriculum present."

    return {
        "skill_id": gap.skill_id,
        "skill_name": gap.skill_name,
        "category": gap.category,
        "max_demand": gap.max_demand,
        "min_horizon": gap.min_horizon,
        "num_curriculum_items": gap.num_items,
        "status": gap.gap_type,
        "priority": gap.priority,
        "update_window": window,
        "recommended_action": action,
        "trigger_reason": trigger,
    }


def compute_gaps(
    high_demand_threshold: float = DEMAND_THRESHOLD,
    overinvest_threshold: float = OVERINVEST_THRESHOLD,
) -> List[Dict[str, Any]]:
    """
    Return structured curriculum gap data for the API.
    """
    gaps = detect_gaps(
        high_demand_threshold=high_demand_threshold,
        overinvest_threshold=overinvest_threshold,
    )
    return [
        _gap_to_dict(
            g,
            high_demand_threshold=high_demand_threshold,
            overinvest_threshold=overinvest_threshold,
        )
        for g in gaps
    ]


def gaps_as_dicts(
    high_demand_threshold: float = DEMAND_THRESHOLD,
    overinvest_threshold: float = OVERINVEST_THRESHOLD,
) -> List[Dict[str, Any]]:
    """Used by FastAPI endpoint."""
    return compute_gaps(
        high_demand_threshold=high_demand_threshold,
        overinvest_threshold=overinvest_threshold,
    )


if __name__ == "__main__":
    gaps = compute_gaps()
    for g in gaps:
        print(g)
