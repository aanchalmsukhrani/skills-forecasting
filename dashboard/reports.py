# dashboard/reports.py

from __future__ import annotations

import csv
import datetime as dt
import io
from typing import Any, Dict, List

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from database.models import Skill, SkillSignal, SkillForecast
from database.setup_db import SessionLocal


def _get_session(session: Session | None = None) -> Session:
    return session or SessionLocal()


def top_rising_skills(
    limit: int = 20,
    horizon: int | None = None,
    category: str | None = None,
    session: Session | None = None,
) -> List[Dict[str, Any]]:
    """
    Compute top rising skills with risk/velocity/emergence metrics.
    """
    session = _get_session(session)

    # Latest monthly demand per skill
    subq = (
        select(
            SkillSignal.skill_id,
            func.strftime("%Y-%m-01", SkillSignal.timestamp).label("month"),
            func.count(SkillSignal.id).label("cnt"),
        )
        .group_by(SkillSignal.skill_id, "month")
        .subquery()
    )

    latest_stmt = (
        select(
            subq.c.skill_id,
            func.max(subq.c.month).label("max_month"),
            func.max(subq.c.cnt).label("latest_cnt"),
        )
        .group_by(subq.c.skill_id)
    )

    latest_map = {r.skill_id: (r.latest_cnt or 0) for r in session.execute(latest_stmt)}

    q = (
        select(
            Skill,
            SkillForecast.horizon_months,
            SkillForecast.predicted_demand,
            SkillForecast.confidence,
        )
        .join(Skill, Skill.id == SkillForecast.skill_id)
        .order_by(SkillForecast.predicted_demand.desc())
    )

    if horizon is not None:
        q = q.where(SkillForecast.horizon_months == horizon)
    if category:
        q = q.where(func.lower(Skill.category) == category.lower())

    rows = session.execute(q.limit(limit)).all()

    max_horizon = max(6, 9, 12)
    result: list[Dict[str, Any]] = []

    for (s, h, d, c) in rows:
        current = float(latest_map.get(s.id, 0.0))
        predicted = float(d)
        emergence = predicted / (current if current > 0 else 1.0)
        velocity = predicted - current
        risk_score = emergence + (velocity / 10.0) + float(c or 0.0)
        trend = "emerging" if emergence >= 1.2 else ("steady" if emergence >= 0.8 else "cooling")

        result.append(
            {
                "skill_id": s.id,
                "skill_name": s.name,
                "category": s.category,
                "horizon_months": h,
                "predicted_demand": predicted,
                "current_demand": current,
                "emergence_score": emergence if h == max_horizon else None,
                "adoption_velocity": velocity if h == max_horizon else None,
                "confidence": float(c),
                "risk_score": risk_score,
                "trend": trend,
            }
        )

    return result


def top_rising_skills_csv(
    limit: int = 20,
    horizon: int | None = None,
    category: str | None = None,
    session: Session | None = None,
) -> io.StringIO:
    """
    Generate CSV export of top rising skills.
    """
    data = top_rising_skills(limit=limit, horizon=horizon, category=category, session=session)
    buffer = io.StringIO()
    writer = csv.DictWriter(
        buffer,
        fieldnames=[
            "skill_id",
            "skill_name",
            "category",
            "horizon_months",
            "predicted_demand",
            "current_demand",
            "emergence_score",
            "adoption_velocity",
            "confidence",
            "risk_score",
            "trend",
        ],
    )
    writer.writeheader()
    writer.writerows(data)
    buffer.seek(0)
    return buffer


def scheduled_insights(
    period: str = "weekly",
    limit: int = 5,
    session: Session | None = None,
) -> Dict[str, Any]:
    """
    Simple automated insight payload that could be emailed on a schedule.
    """
    data = top_rising_skills(limit=limit, session=session)
    highlights = [
        f"{r['skill_name']}: demand {r['predicted_demand']:.1f}, risk {r['risk_score']:.2f}, trend {r['trend']}"
        for r in data
    ]
    return {
        "period": period,
        "generated_at": dt.datetime.utcnow().isoformat() + "Z",
        "highlights": highlights,
        "next_run": (dt.datetime.utcnow() + dt.timedelta(days=7 if period == "weekly" else 30)).isoformat() + "Z",
    }
