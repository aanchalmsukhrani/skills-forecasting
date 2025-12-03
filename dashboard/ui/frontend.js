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

function renderSummary(forecasts, gaps, recs) {
  const totalHigh = forecasts.filter((f) => f.predicted_demand >= 10).length;
  const gapCount = gaps.length;
  const recCount = recs.length;

  document.getElementById("metric-high-demand").textContent = totalHigh;
  document.getElementById("metric-gaps").textContent = gapCount;
  document.getElementById("metric-recs").textContent = recCount;
}

async function loadDashboard() {
  const forecastsBody = document.querySelector("#forecasts tbody");
  const gapsEl = document.getElementById("gaps");
  const recsEl = document.getElementById("recs");

  setLoading(forecastsBody, "Loading forecasts…");
  setLoading(gapsEl, "Loading gaps…");
  setLoading(recsEl, "Loading recommendations…");

  try {
    const [forecasts, gaps, recs] = await Promise.all([
      fetchJSON("/forecasts"),
      fetchJSON("/curriculum/gaps"),
      fetchJSON("/curriculum/recommendations?limit=12"),
    ]);
    renderSummary(forecasts, gaps, recs);
    renderForecasts(forecasts);
    renderGaps(gaps);
    renderRecommendations(recs);
  } catch (err) {
    setError(forecastsBody, err);
    setError(gapsEl, err);
    setError(recsEl, err);
  }
}

document.addEventListener("DOMContentLoaded", loadDashboard);
