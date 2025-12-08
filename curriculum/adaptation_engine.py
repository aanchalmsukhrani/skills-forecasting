# curriculum/adaptation_engine.py

from __future__ import annotations

import datetime as dt
from typing import Any, Dict, List

from sqlalchemy.orm import Session

from database.setup_db import SessionLocal
from .gap_analysis import detect_gaps, update_window_label
from .skill_path_graph import compute_learning_path


def _get_session(session: Session | None = None) -> Session:
    return session or SessionLocal()


def _build_rollout_schedule(min_horizon: int | None) -> Dict[str, Any]:
    """
    Create a lightweight rollout schedule aligned to the forecast horizon.
    """
    today = dt.date.today()
    horizon_months = min_horizon if min_horizon is not None else 9
    target_date = today + dt.timedelta(days=int(horizon_months * 30))

    design_start = today
    build_start = design_start + dt.timedelta(days=10)
    launch_date = min(target_date, build_start + dt.timedelta(days=45))

    return {
        "design_start": design_start.isoformat(),
        "build_start": build_start.isoformat(),
        "launch_target": launch_date.isoformat(),
        "target_window": update_window_label(min_horizon),
    }


def _ab_test_plan(skill_name: str, base_version: str, variant: str) -> Dict[str, Any]:
    return {
        "control": base_version,
        "variant": variant,
        "metrics": ["completion_rate", "time_to_completion", "post_assessment_score"],
        "target_skill": skill_name,
        "duration_days": 21,
        "rollback_on": {
            "metric": "post_assessment_score",
            "threshold_delta": -0.05,  # rollback if variant underperforms by 5%
        },
    }


def _content_briefs(skill_name: str, gap_type: str, version_prefix: str = "v1") -> List[Dict[str, Any]]:
    focus = "net-new core module" if gap_type == "missing" else "augmentation"
    return [
        {
            "version": f"{version_prefix}",
            "title": f"{skill_name} Foundations",
            "format": "video + lab",
            "duration_hours": 3,
            "focus": focus,
            "differentiation": "Hands-on labs, current tooling examples, aligned to forecasted adoption.",
        },
        {
            "version": f"{version_prefix}b",
            "title": f"{skill_name} Accelerator",
            "format": "microlearning + projects",
            "duration_hours": 2,
            "focus": focus,
            "differentiation": "Short-form lessons with applied projects for faster deployment.",
        },
    ]


def generate_adaptation_plan(
    limit: int = 10,
    high_demand_threshold: float = 5.0,
    session: Session | None = None,
) -> List[Dict[str, Any]]:
    """
    Build an adaptation plan that includes rollout schedules, learning paths,
    and simple versioning/A-B testing guidance.
    """
    session = _get_session(session)

    gaps = detect_gaps(
        high_demand_threshold=high_demand_threshold,
        session=session,
    )

    plan: list[Dict[str, Any]] = []
    for idx, g in enumerate(gaps[:limit], start=1):
        learning_path = compute_learning_path(target_skill=g.skill_name)
        rollout = _build_rollout_schedule(g.min_horizon)
        version_base = f"{g.skill_name.lower().replace(' ', '-')}-v0"
        version_candidate = f"{g.skill_name.lower().replace(' ', '-')}-v1"
        ab_plan = _ab_test_plan(g.skill_name, version_base, version_candidate)

        plan.append(
            {
                "rank": idx,
                "skill_id": g.skill_id,
                "skill_name": g.skill_name,
                "gap_type": g.gap_type,
                "priority": round(g.priority, 2),
                "update_window": update_window_label(g.min_horizon),
                "min_horizon_months": g.min_horizon,
                "rollout_schedule": rollout,
                "learning_path": learning_path,
                "content_briefs": _content_briefs(g.skill_name, g.gap_type),
                "ab_test_plan": ab_plan,
                "versioning": {
                    "current": version_base,
                    "next": version_candidate,
                    "rollback": version_base,
                },
            }
        )

    session.close()
    return plan
