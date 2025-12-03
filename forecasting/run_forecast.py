# forecasting/run_forecast.py

from __future__ import annotations

from datetime import datetime

from sqlalchemy import delete

from database.setup_db import SessionLocal
from database.models import SkillForecast
from .feature_engineering import build_skill_timeseries
from .models.ensemble_model import ensemble_forecast


HORIZONS = [6, 9, 12]  # months ahead


def run_all_forecasts(clear_existing: bool = True) -> None:
    session = SessionLocal()
    try:
        if clear_existing:
            session.execute(delete(SkillForecast))
            session.commit()

        ts_by_skill = build_skill_timeseries(min_points=4)
        print(f"[forecast] Building forecasts for {len(ts_by_skill)} skills")

        total_rows = 0

        for skill_id, (skill, series) in ts_by_skill.items():
            for horizon in HORIZONS:
                result = ensemble_forecast(series, horizon_months=horizon)

                sf = SkillForecast(
                    skill_id=skill_id,
                    horizon_months=horizon,
                    predicted_demand=result.mean_forecast,
                    confidence=result.confidence,
                    generated_at=datetime.utcnow(),
                )
                # You could store emergence_score / velocity in extra columns later;
                # for now we log them for analysis.
                session.add(sf)
                total_rows += 1

            session.commit()
            print(
                f"[forecast] Skill {skill.name} ({skill_id}) -> "
                f"horizons {HORIZONS} done"
            )

        print(f"[forecast] Wrote {total_rows} forecast rows into SkillForecast")
    finally:
        session.close()


if __name__ == "__main__":
    run_all_forecasts(clear_existing=True)
