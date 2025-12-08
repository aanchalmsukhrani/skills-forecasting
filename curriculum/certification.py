# curriculum/certification.py

from __future__ import annotations

from typing import Any, Dict, List
from dataclasses import dataclass

from sqlalchemy.orm import Session
from sqlalchemy import select, func

from database.setup_db import SessionLocal
from database.models import Skill, SkillForecast, SkillCurriculumLink
from .gap_analysis import update_window_label


@dataclass
class CertificationBadge:
    skill_id: int
    skill_name: str
    category: str | None
    trajectory: str            # rising / stable / declining
    predicted_demand: float
    current_demand: float
    horizon_months: int
    time_to_readiness_months: int
    coverage: int              # curriculum items count


def _get_session(session: Session | None = None) -> Session:
    return session or SessionLocal()


def _trajectory(predicted: float, current: float, threshold: float = 1.0) -> str:
    delta = predicted - current
    if delta >= threshold:
        return "rising"
    if delta <= -threshold:
        return "declining"
    return "stable"


def certification_badges(limit: int = 20, session: Session | None = None) -> List[Dict[str, Any]]:
    """
    Produce certification badges with demand trajectory and readiness windows.
    """
    session = _get_session(session)

    stmt = (
        select(
            Skill.id.label("skill_id"),
            Skill.name.label("skill_name"),
            Skill.category.label("category"),
            func.max(SkillForecast.predicted_demand).label("predicted_demand"),
            func.min(SkillForecast.horizon_months).label("horizon"),
            func.count(func.distinct(SkillCurriculumLink.curriculum_id)).label("coverage"),
        )
        .join(SkillForecast, Skill.id == SkillForecast.skill_id)
        .outerjoin(SkillCurriculumLink, Skill.id == SkillCurriculumLink.skill_id)
        .group_by(Skill.id, Skill.name, Skill.category)
        .order_by(func.max(SkillForecast.predicted_demand).desc())
        .limit(limit)
    )

    rows = session.execute(stmt).all()

    badges: list[CertificationBadge] = []
    for r in rows:
        predicted = float(r.predicted_demand or 0.0)
        current = predicted * 0.8 if predicted else 0.0  # fallback proxy
        traj = _trajectory(predicted, current)
        horizon = int(r.horizon or 6)
        readiness = max(1, min(horizon, 12))
        badges.append(
            CertificationBadge(
                skill_id=r.skill_id,
                skill_name=r.skill_name,
                category=r.category,
                trajectory=traj,
                predicted_demand=predicted,
                current_demand=current,
                horizon_months=horizon,
                time_to_readiness_months=readiness,
                coverage=int(r.coverage or 0),
            )
        )

    return [
        {
            "skill_id": b.skill_id,
            "skill_name": b.skill_name,
            "category": b.category,
            "trajectory": b.trajectory,
            "predicted_demand": b.predicted_demand,
            "current_demand": b.current_demand,
            "horizon_months": b.horizon_months,
            "time_to_readiness_months": b.time_to_readiness_months,
            "coverage": b.coverage,
            "badge_label": f"{b.skill_name} · {b.trajectory} · {update_window_label(b.horizon_months)}",
        }
        for b in badges
    ]


def competitive_report(limit: int = 10, session: Session | None = None) -> Dict[str, Any]:
    """
    Lightweight competitive differentiation report.
    """
    badges = certification_badges(limit=limit, session=session)
    gaps = sum(1 for b in badges if b["coverage"] == 0)

    return {
        "top_skills": badges,
        "summary": {
            "total_badges": len(badges),
            "zero_coverage": gaps,
            "rising": sum(1 for b in badges if b["trajectory"] == "rising"),
            "stable": sum(1 for b in badges if b["trajectory"] == "stable"),
            "declining": sum(1 for b in badges if b["trajectory"] == "declining"),
        },
        "narrative": "Future-proof skills layer highlighting demand trajectory, readiness windows, and curriculum coverage.",
    }
