# dashboard/api.py

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select, func

from database.setup_db import SessionLocal
from database.models import Skill, SkillSignal, SkillForecast
from curriculum.gap_analysis import gaps_as_dicts
from curriculum.skill_path_graph import compute_learning_path
from curriculum.recommendations import generate_recommendations
from curriculum.adaptation_engine import generate_adaptation_plan
from curriculum.certification import certification_badges, competitive_report
from dashboard.reports import top_rising_skills, top_rising_skills_csv, scheduled_insights
from dashboard.validation import backtest_metrics, retrain_plan, record_feedback
from fastapi import Response, Body

app = FastAPI(title="Skills Demand Forecasting API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/skills")
def list_skills(limit: int = 100):
    session = SessionLocal()
    try:
        q = select(Skill).limit(limit)
        skills = session.execute(q).scalars().all()
        return [
            {
                "id": s.id,
                "name": s.name,
                "category": s.category,
                "description": s.description,
            }
            for s in skills
        ]
    finally:
        session.close()


@app.get("/skills/{skill_id}/timeseries")
def skill_timeseries(skill_id: int):
    session = SessionLocal()
    try:
        skill = session.get(Skill, skill_id)
        if not skill:
            raise HTTPException(status_code=404, detail="Skill not found")

        q = (
            select(
                func.strftime("%Y-%m-01", SkillSignal.timestamp).label("month"),
                func.count(SkillSignal.id),
            )
            .where(SkillSignal.skill_id == skill_id)
            .group_by("month")
            .order_by("month")
        )

        rows = session.execute(q).all()

        return {
            "skill": {
                "id": skill.id,
                "name": skill.name,
                "category": skill.category,
            },
            "timeseries": [{"month": m, "count": int(c)} for m, c in rows],
        }
    finally:
        session.close()


@app.get("/forecasts")
def forecasts(limit: int = 50):
    """
    Base forecasts plus current demand, emergence score, and adoption velocity.
    """
    session = SessionLocal()
    try:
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
        rows = session.execute(q).all()

        # Latest monthly demand per skill (for velocity/emergence)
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

        latest_map = {
            r.skill_id: (r.latest_cnt or 0) for r in session.execute(latest_stmt)
        }

        max_horizon = max(6, 9, 12)
        result = []

        for (s, h, d, c) in rows:
            current = float(latest_map.get(s.id, 0.0))

            emergence = None
            velocity = None
            if h == max_horizon:
                denom = current if current > 0 else 1.0
                emergence = float(d) / denom
                velocity = float(d) - current

            result.append(
                {
                    "skill_id": s.id,
                    "skill_name": s.name,
                    "category": s.category,
                    "horizon_months": h,
                    "predicted_demand": float(d),
                    "confidence": float(c),
                    "current_demand": current,
                    "emergence_score": emergence,
                    "adoption_velocity": velocity,
                }
            )

        return result
    finally:
        session.close()


@app.get("/curriculum/recommendations")
def curriculum_recommendations(limit: int = 20):
    recs = generate_recommendations(top_n=limit)
    return recs


@app.get("/curriculum/adaptation")
def curriculum_adaptation(limit: int = 10):
    """
    Intelligent curriculum adaptation plan with rollout schedules and versioning.
    """
    return generate_adaptation_plan(limit=limit)


@app.get("/certification/badges")
def cert_badges(limit: int = 20):
    """
    Future-proof skills certification badges with trajectory metadata.
    """
    return certification_badges(limit=limit)


@app.get("/certification/competitive_report")
def cert_competitive_report(limit: int = 10):
    """
    Competitive differentiation snapshot for enterprise clients.
    """
    return competitive_report(limit=limit)


@app.get("/reports/top_rising")
def reports_top_rising(limit: int = 20, horizon: int | None = None, category: str | None = None):
    """
    Internal dashboard feed: top rising skills with risk scores.
    """
    return top_rising_skills(limit=limit, horizon=horizon, category=category)


@app.get("/reports/top_rising.csv")
def reports_top_rising_csv(limit: int = 20, horizon: int | None = None, category: str | None = None):
    """
    CSV export of top rising skills.
    """
    buffer = top_rising_skills_csv(limit=limit, horizon=horizon, category=category)
    return Response(
        content=buffer.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=top_rising_skills.csv"},
    )


@app.get("/reports/insights")
def reports_insights(period: str = "weekly", limit: int = 5):
    """
    Automated insight payload (weekly/monthly).
    """
    return scheduled_insights(period=period, limit=limit)


@app.get("/validation/backtest")
def validation_backtest(limit: int = 50, horizon: int | None = None):
    """
    Back-test forecasts vs latest observed demand (MAE/MAPE/bias, top items).
    """
    return backtest_metrics(limit=limit, horizon=horizon)


@app.get("/validation/retrain_plan")
def validation_retrain_plan(period_days: int = 7):
    """
    Suggested retrain cadence.
    """
    return retrain_plan(period_days=period_days)


@app.post("/feedback")
def submit_feedback(source: str = Body("", embed=True), comment: str = Body(..., embed=True)):
    """
    Collect feedback from curriculum/enterprise teams.
    """
    return record_feedback(source=source or "unknown", comment=comment)


@app.get("/curriculum/gaps")
def curriculum_gaps():
    """
    Return curriculum gaps / over-investment suggestions.
    """
    return gaps_as_dicts()


@app.get("/curriculum/learning_path")
def learning_path(skill_name: str):
    """
    Get an ordered list of prerequisite skills ending in `skill_name`.
    """
    path = compute_learning_path(skill_name)
    if not path:
        return {"skill_name": skill_name, "path": [], "message": "skill not found"}
    return {"skill_name": skill_name, "path": path}
