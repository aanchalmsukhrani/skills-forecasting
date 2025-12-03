# forecasting/feature_engineering.py

from __future__ import annotations

from typing import Dict, Tuple

import pandas as pd
from sqlalchemy import func, select

from database.setup_db import SessionLocal
from database.models import Skill, SkillSignal


def build_skill_timeseries(min_points: int = 4) -> Dict[int, Tuple[Skill, pd.Series]]:
    """
    Aggregate SkillSignal rows into monthly time series for each skill.
    Returns: {skill_id: (SkillObj, pandas.Series indexed by month)}
    """
    session = SessionLocal()
    try:
        q = (
            select(
                SkillSignal.skill_id,
                func.strftime("%Y-%m-01", SkillSignal.timestamp).label("month"),
                func.sum(SkillSignal.weight),
            )
            .group_by(SkillSignal.skill_id, "month")
            .order_by(SkillSignal.skill_id, "month")
        )

        rows = session.execute(q).all()
        if not rows:
            return {}

        df = pd.DataFrame(rows, columns=["skill_id", "month", "value"])
        df["month"] = pd.to_datetime(df["month"])

        ts_by_skill: Dict[int, Tuple[Skill, pd.Series]] = {}
        for skill_id, group in df.groupby("skill_id"):
            group = group.sort_values("month")
            series = pd.Series(group["value"].values, index=group["month"])
            if len(series) < min_points:
                continue
            skill = session.get(Skill, skill_id)
            if not skill:
                continue
            ts_by_skill[skill_id] = (skill, series)

        return ts_by_skill
    finally:
        session.close()
