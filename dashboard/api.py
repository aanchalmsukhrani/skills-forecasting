# dashboard/api.py

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select, func

from database.setup_db import SessionLocal
from database.models import Skill, SkillSignal, SkillForecast
from curriculum.gap_analysis import gaps_as_dicts
from curriculum.skill_path_graph import compute_learning_path
from curriculum.recommendations import generate_recommendations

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
