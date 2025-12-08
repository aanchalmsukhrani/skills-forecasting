# Phase 10 — IP Finalization & Patent Prep

This document captures the system architecture, monitoring, models, curriculum adaptation logic, certification layer, and a draft claim outline to support IP work (US + PCT). Consult counsel before filing.

## System Architecture (Text Map)
- **Ingestion layer**: agents/*, ingestion/* — gathers raw signals (news, repos, jobs, discussions) into SkillSignal/RawSignal tables.
- **Processing/forecasting**: forecasting/* — feature generation and SkillForecast modeling per skill, horizon (6/9/12m).
- **Curriculum intelligence**: curriculum/gap_analysis.py, recommendations.py, adaptation_engine.py — gap detection, recommendations, rollout schedules, A/B plans.
- **Certification layer**: curriculum/certification.py — demand trajectory badges and competitive summaries.
- **Reporting/validation**: dashboard/reports.py, dashboard/validation.py — top rising skills, CSV export, back-test metrics, retrain cadence, feedback capture.
- **API & UI**: dashboard/api.py exposes endpoints; dashboard/ui/* renders dashboards (gaps, recommendations, adaptation, badges, reporting, validation, insights).
- **Database**: database/models.py, setup_db — SQLAlchemy ORM over SQLite (or external DB).

## Data Flows (Text)
1) Raw signals → SkillSignal/RawSignal (ingestion layer).
2) Forecasting jobs write SkillForecast(skill_id, horizon, predicted_demand, confidence).
3) Gap/recommendation/adaptation modules join Skills + SkillForecast + SkillCurriculumLink to detect gaps and propose actions.
4) Certification badges use forecast vs coverage to assign trajectory/readiness badges.
5) Reporting/validation combines forecasts with latest observed demand for risk/rising, back-test metrics, CSV exports.
6) Feedback endpoint logs human feedback for future retraining/triage.

## Monitoring & Feedback
- **Back-test metrics**: `/validation/backtest` returns MAE/MAPE/bias using latest demand vs forecast.
- **Retrain cadence**: `/validation/retrain_plan` suggests weekly refresh; hook into cron/CI.
- **Feedback intake**: `/feedback` POST to append JSONL log at dashboard/feedback_log.jsonl (wire to ticketing later).
- **Insights**: `/reports/insights` for scheduled highlights.

## Models & Adaptation Logic
- Forecast horizons (6/9/12m); risk/emergence/velocity derived in dashboard/reports.py.
- Gap types: missing/under_covered/over_covered with update windows and actions (curriculum/gap_analysis.py).
- Recommendations: ties gaps to learning paths and existing catalog.
- Adaptation engine: rollout schedule, content briefs, versioning/A-B, rollback (curriculum/adaptation_engine.py).
- Certification badges: trajectory (rising/stable/declining), coverage, readiness window (curriculum/certification.py).

## Draft Claim Themes (for counsel refinement)
1) **Signal-to-curriculum pipeline** that transforms multi-source skill signals into time-horizon demand forecasts and maps them to curriculum coverage to auto-detect gaps/over-investment.
2) **Adaptive curriculum engine** that generates rollout schedules with prerequisite-aware learning paths, content briefs, and A/B-ready versioning tied to forecast horizons and demand trajectories.
3) **Certification badge layer** that encodes demand trajectory, readiness window, and coverage sufficiency into machine-generated badges for enterprise consumption.
4) **Closed-loop validation** that back-tests forecasts against current signals, updates retrain cadences, and ingests human feedback to adjust recommendations and rollout plans.
5) **Enterprise reporting layer** that filters by horizon/category and exports risk-ranked skills with automated insights and CSV outputs.

## Suggested Deliverables to Counsel
- This document plus:
  - Updated README with system overview and endpoints.
  - Sequence diagrams (can be produced from the text above using a diagramming tool).
  - Data dictionary (Skill, SkillSignal, SkillForecast, SkillCurriculumLink, CurriculumItem).
  - Evidence of back-test metrics and validation outputs (sample JSON from `/validation/backtest`).

## Automation Runbook (End-to-End)
- **Prereqs**: Python 3.11+, `pip install -r requirements.txt`, `.env` populated (DB URL, GitHub, Adzuna, NewsAPI, optional Reddit/StackExchange/OpenAI).
- **Initialize DB**: `python database/setup_db.py` (creates tables).
- **Daily ingest (cron/CI)**: run agents in parallel/series: \
  `python agents/job_agent.py` (Adzuna) • `python agents/news_agent.py` (NewsAPI) • `python agents/forum_agent.py` (Reddit) • `python agents/github_agent.py` (GitHub repos) • `python agents/stackoverflow_agent.py` (Stack Overflow).
- **Transform + enrich**: `python processing/skill_extraction.py` (turns RawSignal → Skill + SkillSignal) then optional taxonomy mapping or cleaning steps in `processing/`.
- **Model refresh**: `python forecasting/run_forecast.py` (rebuilds forecasts for 6/9/12m horizons; clears old forecasts by default).
- **Serve API/UI**: `uvicorn dashboard.api:app --reload --port 8000` (endpoints under `/health`, `/reports/*`, `/validation/*`, `/curriculum/*`).
- **Scheduling options**: (a) cron job with shell script chaining the commands above; (b) GitHub Actions runner or other CI hitting the same commands on a self-hosted box; (c) systemd timer if running on a VM.
- **Monitoring hooks**: after each run hit `/validation/backtest` and `/validation/retrain_plan`; alert on MAE/MAPE thresholds; push `/reports/insights` payload to email/Slack if desired.

## Next Steps (non-code)
- Produce one-page architecture and data-flow diagrams.
- Generate example reports/CSVs and include in a “specimen” folder if desired.
- Formalize retrain job schedule (cron/CI) and monitoring alerts around MAE/MAPE thresholds.
- Run a short historical back-test (if historical signals exist) and archive results for IP appendix.
