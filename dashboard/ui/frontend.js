// dashboard/ui/frontend.js
// Simple single-page dashboard for Skills Demand Forecasting.

const API_BASE = "http://127.0.0.1:8000";

async function fetchJSON(path) {
  const resp = await fetch(`${API_BASE}${path}`);
  if (!resp.ok) {
    throw new Error(`Request failed: ${resp.status}`);
  }
  return resp.json();
}

function setLoading(el, message = "Loading…") {
  el.innerHTML = `<div class="loader">${message}</div>`;
}

function setError(el, err) {
  el.innerHTML = `<div class="error">⚠️ ${err.message || err}</div>`;
}

function renderForecasts(data) {
  const el = document.querySelector("#forecasts tbody");
  if (!data.length) {
    el.innerHTML = `<tr><td colspan="6" class="muted">No forecasts yet.</td></tr>`;
    return;
  }
  el.innerHTML = data
    .slice(0, 25)
    .map(
      (f) => `
        <tr>
          <td>${f.skill_name}</td>
          <td>${f.category || "—"}</td>
          <td>${f.horizon_months}m</td>
          <td>${f.predicted_demand.toFixed(1)}</td>
          <td>${f.current_demand?.toFixed(1) ?? "—"}</td>
          <td>${f.adoption_velocity?.toFixed(1) ?? "—"}</td>
        </tr>
      `
    )
    .join("");
}

function renderGaps(data) {
  const el = document.getElementById("gaps");
  if (!data.length) {
    el.innerHTML = `<div class="muted">No curriculum gaps detected.</div>`;
    return;
  }
  el.innerHTML = data
    .slice(0, 12)
    .map(
      (g) => `
        <article class="gap-card">
          <div class="gap-header">
            <div>
              <h3>${g.skill_name}</h3>
              <p class="muted">${g.category || "General"} · Horizon ${g.min_horizon || "—"}m</p>
            </div>
            <span class="badge ${g.status}">${g.status.replace("_", " ")}</span>
          </div>
          <p class="action">${g.recommended_action}</p>
          <p class="reason">${g.trigger_reason}</p>
          <div class="meta">
            <span>Demand: ${g.max_demand.toFixed(1)}</span>
            <span>Curriculum items: ${g.num_curriculum_items}</span>
            <span>Update window: ${g.update_window}</span>
          </div>
        </article>
      `
    )
    .join("");
}

function renderRecommendations(data) {
  const el = document.getElementById("recs");
  if (!data.length) {
    el.innerHTML = `<div class="muted">No curriculum recommendations yet.</div>`;
    return;
  }
  el.innerHTML = data
    .slice(0, 10)
    .map((r) => {
      const items = (r.existing_items || [])
        .map(
          (c) =>
            `<li><a href="${c.url}" target="_blank" rel="noreferrer">${c.title}</a> — ${c.provider} (${c.difficulty || "n/a"})</li>`
        )
        .join("");
      const path = (r.learning_path || []).join(" → ") || "None";
      return `
        <article class="rec-card">
          <header>
            <div>
              <h3>${r.skill_name}</h3>
              <p class="muted">${r.category || "General"} · Update ${r.update_window}</p>
            </div>
            <span class="badge ${r.gap_type}">${r.gap_type.replace("_", " ")}</span>
          </header>
          <p class="action">${r.recommended_action}</p>
          <div class="meta">
            <span>Demand: ${r.max_forecast_demand.toFixed(1)}</span>
            <span>Existing: ${r.num_existing_items}</span>
            <span>Priority: ${r.priority.toFixed(1)}</span>
          </div>
          <div class="lists">
            <div>
              <p class="muted label">Existing curriculum</p>
              <ul class="inline-list">${items || "<li class='muted'>None</li>"}</ul>
            </div>
            <div>
              <p class="muted label">Learning path</p>
              <p>${path}</p>
            </div>
          </div>
        </article>
      `;
    })
    .join("");
}

function renderAdaptation(data) {
  const el = document.getElementById("adaptation");
  if (!data.length) {
    el.innerHTML = `<div class="muted">No adaptation plans yet. Ensure /curriculum/adaptation returns data.</div>`;
    return;
  }
  el.innerHTML = data
    .slice(0, 6)
    .map((p) => {
      const rollout = p.rollout_schedule || {};
      const ab = p.ab_test_plan || {};
      const rollback = (ab.rollback_on || {});
      const briefs = (p.content_briefs || [])
        .map(
          (b) =>
            `<li><strong>${b.title}</strong> (${b.format}, ${b.duration_hours}h) — ${b.differentiation}</li>`
        )
        .join("");
      const path = (p.learning_path || []).join(" → ") || "None";
      return `
        <article class="adapt-card">
          <header>
            <div>
              <h3>${p.skill_name}</h3>
              <p class="muted">Window ${p.update_window} · Horizon ${p.min_horizon_months || "—"}m</p>
            </div>
            <span class="badge ${p.gap_type}">${p.gap_type.replace("_", " ")}</span>
          </header>
          <p class="action">Priority: ${Number(p.priority ?? 0).toFixed(1)} · Rollout target ${rollout.launch_target || "tbd"}</p>
          <div class="meta">
            <span>Design: ${rollout.design_start || "tbd"}</span>
            <span>Build: ${rollout.build_start || "tbd"}</span>
            <span>Launch: ${rollout.launch_target || "tbd"}</span>
          </div>
          <div class="lists">
            <div>
              <p class="muted label">Content briefs</p>
              <ul class="inline-list">${briefs}</ul>
            </div>
            <div>
              <p class="muted label">Learning path</p>
              <p>${path}</p>
            </div>
          </div>
          <p class="muted label">A/B plan</p>
          <p class="reason">Control: ${ab.control || "—"}, Variant: ${ab.variant || "—"} · Rollback if ${rollback.metric || "metric"} drops ${rollback.threshold_delta ? Math.abs(rollback.threshold_delta * 100) : "0"}%</p>
        </article>
      `;
    })
    .join("");
}

function renderBadges(data) {
  const el = document.getElementById("badges");
  if (!data.length) {
    el.innerHTML = `<div class="muted">No badges yet.</div>`;
    return;
  }
  el.innerHTML = data
    .map(
      (b) => `
      <article class="badge-card">
        <div class="badge-header">
          <h3>${b.skill_name}</h3>
          <span class="badge ${b.trajectory}">${b.trajectory}</span>
        </div>
        <p class="muted">${b.category || "General"} · Horizon ${b.horizon_months}m</p>
        <p class="action">${b.badge_label || "Certification badge"}</p>
        <p class="reason">Demand: ${b.predicted_demand.toFixed(1)} · Readiness: ${b.time_to_readiness_months}m · Coverage: ${b.coverage}</p>
      </article>
      `
    )
    .join("");
}

function renderReport(report) {
  const el = document.getElementById("cert-report");
  if (!report || !report.summary) {
    el.innerHTML = `<div class="muted">No report data.</div>`;
    return;
  }
  const s = report.summary;
  el.innerHTML = `
    <div class="card report-card">
      <p class="muted">Competitive snapshot</p>
      <div class="meta">
        <span>Total badges: ${s.total_badges}</span>
        <span>Rising: ${s.rising}</span>
        <span>Stable: ${s.stable}</span>
        <span>Declining: ${s.declining}</span>
        <span>Zero coverage: ${s.zero_coverage}</span>
      </div>
      <p class="reason">${report.narrative || ""}</p>
    </div>
  `;
}

function renderInsights(insights) {
  const el = document.getElementById("insights");
  if (!insights || !insights.highlights || !insights.highlights.length) {
    el.innerHTML = `<div class="muted">No automated insights yet.</div>`;
    return;
  }
  el.innerHTML = insights.highlights
    .map(
      (h) => `
        <div class="insight-card">
          <p class="muted">${insights.period} · Next: ${insights.next_run}</p>
          <p class="action">${h}</p>
        </div>
      `
    )
    .join("");
}

function renderSummary(forecasts, gaps, recs) {
  const totalHigh = forecasts.filter((f) => f.predicted_demand >= 10).length;
  const gapCount = gaps.length;
  const recCount = recs.length;

  document.getElementById("metric-high-demand").textContent = totalHigh;
  document.getElementById("metric-gaps").textContent = gapCount;
  document.getElementById("metric-recs").textContent = recCount;
}

function renderValidation(backtest) {
  const el = document.getElementById("validation");
  if (!backtest) {
    el.innerHTML = `<div class="muted">No validation data.</div>`;
    return;
  }
  el.innerHTML = `
    <div class="card">
      <p class="muted">Back-test (latest vs forecast)</p>
      <div class="meta">
        <span>Count: ${backtest.count}</span>
        <span>MAE: ${backtest.mae.toFixed(2)}</span>
        <span>MAPE: ${(backtest.mape * 100).toFixed(1)}%</span>
        <span>Bias: ${backtest.bias.toFixed(2)}</span>
      </div>
    </div>
  `;
}

function renderTopSkills(data) {
  const el = document.querySelector("#top-skills tbody");
  if (!data || !data.length) {
    el.innerHTML = `<tr><td colspan="7" class="muted">No data. Apply different filters.</td></tr>`;
    return;
  }
  el.innerHTML = data
    .map(
      (r) => `
        <tr>
          <td>${r.skill_name}</td>
          <td>${r.category || "—"}</td>
          <td>${r.horizon_months}m</td>
          <td>${r.predicted_demand?.toFixed(1) ?? "—"}</td>
          <td>${r.current_demand?.toFixed(1) ?? "—"}</td>
          <td>${r.risk_score ? r.risk_score.toFixed(2) : "—"}</td>
          <td>${r.trend || "—"}</td>
        </tr>
      `
    )
    .join("");
}

async function loadTopSkillsWithFilters() {
  const horizonVal = document.getElementById("filter-horizon").value;
  const categoryVal = document.getElementById("filter-category").value.trim();
  const qs = new URLSearchParams();
  if (horizonVal) qs.set("horizon", horizonVal);
  if (categoryVal) qs.set("category", categoryVal);

  const tbody = document.querySelector("#top-skills tbody");
  setLoading(tbody, "Loading rising skills…");
  try {
    const data = await fetchJSON(`/reports/top_rising?${qs.toString()}`);
    renderTopSkills(data);
    const exportBtn = document.getElementById("btn-export-csv");
    exportBtn.href = `${API_BASE}/reports/top_rising.csv?${qs.toString()}`;
  } catch (err) {
    setError(tbody, err);
  }
}

async function loadDashboard() {
  const forecastsBody = document.querySelector("#forecasts tbody");
  const gapsEl = document.getElementById("gaps");
  const recsEl = document.getElementById("recs");
  const adaptationEl = document.getElementById("adaptation");
  const badgesEl = document.getElementById("badges");
  const reportEl = document.getElementById("cert-report");
  const topSkillsEl = document.querySelector("#top-skills tbody");

  setLoading(forecastsBody, "Loading forecasts…");
  setLoading(gapsEl, "Loading gaps…");
  setLoading(recsEl, "Loading recommendations…");
  setLoading(adaptationEl, "Loading adaptation plan…");
  setLoading(badgesEl, "Loading certification badges…");
  setLoading(reportEl, "Loading competitive report…");
  setLoading(topSkillsEl, "Loading rising skills…");
  setLoading(document.getElementById("insights"), "Loading insights…");
  setLoading(document.getElementById("validation"), "Loading back-test…");

  try {
    const [forecasts, gaps, recs, adaptation, badges, report, topSkills, insights, backtest] = await Promise.all([
      fetchJSON("/forecasts"),
      fetchJSON("/curriculum/gaps"),
      fetchJSON("/curriculum/recommendations?limit=12"),
      fetchJSON("/curriculum/adaptation?limit=12"),
      fetchJSON("/certification/badges?limit=12"),
      fetchJSON("/certification/competitive_report?limit=8"),
      fetchJSON("/reports/top_rising?limit=12"),
      fetchJSON("/reports/insights?period=weekly&limit=5"),
      fetchJSON("/validation/backtest"),
    ]);
    renderSummary(forecasts, gaps, recs);
    renderForecasts(forecasts);
    renderGaps(gaps);
    renderRecommendations(recs);
    renderAdaptation(adaptation);
    renderBadges(badges);
    renderReport(report);
    renderTopSkills(topSkills);
    renderInsights(insights);
    renderValidation(backtest);
  } catch (err) {
    setError(forecastsBody, err);
    setError(gapsEl, err);
    setError(recsEl, err);
    setError(adaptationEl, err);
    setError(badgesEl, err);
    setError(reportEl, err);
    setError(topSkillsEl, err);
    setError(document.getElementById("insights"), err);
  }
}

document.addEventListener("DOMContentLoaded", loadDashboard);

document.addEventListener("DOMContentLoaded", () => {
  document.getElementById("btn-apply-filters").addEventListener("click", (e) => {
    e.preventDefault();
    loadTopSkillsWithFilters();
  });
  const exportBtn = document.getElementById("btn-export-csv");
  exportBtn.href = `${API_BASE}/reports/top_rising.csv`;

  // Feedback submission (simple prompt)
  const feedbackBtn = document.getElementById("btn-feedback");
  if (feedbackBtn) {
    feedbackBtn.addEventListener("click", async () => {
      const comment = prompt("Enter feedback for the forecasting/curriculum engine:");
      if (!comment) return;
      try {
        await fetch(`${API_BASE}/feedback`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ source: "ui", comment }),
        });
        alert("Thanks! Feedback recorded.");
      } catch (err) {
        alert(`Error sending feedback: ${err}`);
      }
    });
  }
});
