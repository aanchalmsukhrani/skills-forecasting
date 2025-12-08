# dashboard/validation.py

from __future__ import annotations

import datetime as dt
import json
from pathlib import Path
from typing import Any, Dict, List

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from database.models import Skill, SkillSignal, SkillForecast
from database.setup_db import SessionLocal

FEEDBACK_LOG = Path(__file__).resolve().parent / "feedback_log.jsonl"


def _get_session(session: Session | None = None) -> Session:
    return session or SessionLocal()


def backtest_metrics(
    horizon: int | None = None,
    limit: int = 50,
    session: Session | None = None,
) -> Dict[str, Any]:
    """
    Compare forecasts to latest observed demand and emit simple error metrics.
    Not a full historical back-test, but a sanity check against current signals.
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
        .limit(limit)
    )
    if horizon is not None:
        q = q.where(SkillForecast.horizon_months == horizon)

    rows = session.execute(q).all()

    records: list[dict[str, Any]] = []
    errors: list[float] = []
    ape: list[float] = []
    bias_list: list[float] = []

    for (s, h, pred, conf) in rows:
        actual = float(latest_map.get(s.id, 0.0))
        predicted = float(pred or 0.0)
        err = predicted - actual
        errors.append(err)
        if actual > 0:
            ape.append(abs(err) / actual)
        bias_list.append(err)

        records.append(
            {
                "skill_id": s.id,
                "skill_name": s.name,
                "category": s.category,
                "horizon_months": h,
                "predicted": predicted,
                "actual": actual,
                "error": err,
                "confidence": float(conf or 0.0),
            }
        )

    mae = sum(abs(e) for e in errors) / len(errors) if errors else 0.0
    mape = sum(ape) / len(ape) if ape else 0.0
    bias = sum(bias_list) / len(bias_list) if bias_list else 0.0

    return {
        "generated_at": dt.datetime.utcnow().isoformat() + "Z",
        "count": len(records),
        "mae": mae,
        "mape": mape,
        "bias": bias,
        "items": records[:10],
    }


def retrain_plan(period_days: int = 7) -> Dict[str, Any]:
    """
    Simple retrain cadence recommendation.
    """
    today = dt.date.today()
    next_run = today + dt.timedelta(days=period_days)
    return {
        "cadence_days": period_days,
        "next_retrain": next_run.isoformat(),
        "reason": "Refresh forecasts weekly to incorporate new signals and feedback.",
    }


def record_feedback(source: str, comment: str) -> Dict[str, Any]:
    """
    Append feedback to a local JSONL file for manual review.
    """
    entry = {
        "source": source,
        "comment": comment,
        "received_at": dt.datetime.utcnow().isoformat() + "Z",
    }
    try:
        FEEDBACK_LOG.parent.mkdir(parents=True, exist_ok=True)
        with FEEDBACK_LOG.open("a") as f:
            f.write(json.dumps(entry) + "\n")
    except Exception:
        # If writing fails, still return the entry for API visibility
        pass
    return entry
