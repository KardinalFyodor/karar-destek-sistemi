const state = {
  overview: null,
  refreshTimer: null,
};

async function fetchJSON(url, options = {}) {
  const response = await fetch(url, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  const payload = await response.json();
  if (!response.ok) {
    throw new Error(payload.error || "Istek basarisiz.");
  }
  return payload;
}

function toneClass(tone) {
  return `tone-${tone || "guarded"}`;
}

function confidenceClass(tone) {
  return `confidence-${tone || "medium"}`;
}

function prettyLabel(key) {
  const map = {
    weather: "Hava",
    aircraft: "Ucak",
    human_factors: "Insan faktorleri",
    operations: "Operasyon",
    route_complexity: "Rota karmasikligi",
    fatigue_score: "Yorgunluk",
    stress_score: "Stres",
    cognitive_load_score: "Bilissel yuk",
    decision_risk_score: "Karar riski",
    kalkis: "Kalkis",
    seyir: "Seyir",
    inis: "Inis",
  };
  return map[key] || key.replaceAll("_", " ");
}

function toTitleCase(value) {
  return value
    .replaceAll("_", " ")
    .split(" ")
    .map((chunk) => (chunk ? chunk[0].toUpperCase() + chunk.slice(1) : chunk))
    .join(" ");
}

function setGauge(value, tone) {
  const gauge = document.getElementById("gauge");
  const text = document.getElementById("gauge-text");
  const degrees = Math.round((value / 100) * 360);
  const colors = {
    low: "#6ed3be",
    guarded: "#c89a52",
    elevated: "#ffb65d",
    high: "#ff7f66",
    critical: "#ff5959",
  };
  const color = colors[tone] || colors.guarded;
  gauge.style.background = `conic-gradient(${color} ${degrees}deg, rgba(255,255,255,0.08) ${degrees}deg)`;
  text.textContent = value;
}

function appendMessage(content, type = "assistant") {
  const log = document.getElementById("chat-log");
  const message = document.createElement("div");
  message.className = `message ${type}`;
  message.textContent = content;
  log.appendChild(message);
  log.scrollTop = log.scrollHeight;
}

function renderQuestionButtons(rootId, questions, dataKey) {
  const root = document.getElementById(rootId);
  root.innerHTML = questions
    .map(
      (question) =>
        `<button type="button" class="chip-btn" data-${dataKey}="${question.replaceAll('"', "&quot;")}">${question}</button>`
    )
    .join("");

  root.querySelectorAll(`[data-${dataKey}]`).forEach((button) => {
    button.addEventListener("click", async () => {
      await sendChat(button.dataset[dataKey]);
    });
  });
}

function renderQuestionChips(questions) {
  renderQuestionButtons("question-chips", questions, "question");
}

function renderFollowupChips(questions) {
  renderQuestionButtons("followup-chips", questions, "followup");
}

function renderAIStatus(ai) {
  const status = document.getElementById("ai-status");
  if (!status || !ai) return;
  const mode = ai.enabled ? "Canli Gemini API aktif" : "API anahtari yok: kural tabanli yedek mod aktif";
  status.textContent = `${mode} | Model: ${ai.model} | Mod: ${ai.mode}`;
  status.classList.toggle("live", Boolean(ai.enabled));
}

function seedChat(data) {
  const log = document.getElementById("chat-log");
  if (log.children.length) return;
  appendMessage(
    `${data.flight.origin} -> ${data.flight.destination} icin canli analiz hazir. Dispatch, veri kalitesi, METAR/TAF veya alternate durumunu sorabilirsin.`
  );
  renderQuestionChips([
    "Bu ucus su an guvenli mi?",
    "Dispatch karari ne?",
    "Detayli analiz yap",
    "Veri kalitesi nasil?",
    "Varis TAF nedir?",
    "Alternate durumu nedir?",
    "En riskli faz hangisi?",
    "Oncelikli oneriler neler?",
  ]);
  renderFollowupChips([]);
}

function cardMarkup(label, value) {
  return `
    <div class="meta-card">
      <span>${label}</span>
      <strong>${value}</strong>
    </div>
  `;
}

function renderMeta(data) {
  const { flight, weather, operations, aircraft } = data;
  const meta = [
    ["Kalkis", `${flight.origin} / ${weather.departure.station_name}`],
    ["Varis", `${flight.destination} / ${weather.arrival.station_name}`],
    ["Alternate", `${flight.alternate} / ${weather.alternate.station_name}`],
    ["Hava ozeti", weather.wx_summary],
    ["Kaynak", `${weather.source} (${weather.source_status})`],
    ["Delay and slot", `${operations.delay_probability}% delay | slot ${operations.slot_pressure}`],
    ["Dispatch", aircraft.dispatch_status],
    ["System warnings", aircraft.system_warnings.join(", ") || "Yok"],
    ["Weather window", weather.analysis?.weather_window || "Izleniyor"],
  ];

  document.getElementById("flight-meta").innerHTML = meta.map(([label, value]) => cardMarkup(label, value)).join("");

  document.getElementById("origin-input").value = flight.origin;
  document.getElementById("destination-input").value = flight.destination;
  document.getElementById("alternate-input").value = flight.alternate;
  document.getElementById("route-pill").textContent = `${flight.origin} -> ${flight.destination}`;
  document.getElementById("airport-a").textContent = flight.origin;
  document.getElementById("airport-b").textContent = flight.destination;
  document.getElementById("airport-c").textContent = flight.alternate;
  document.getElementById("storm-value").textContent = weather.storm_risk;
  document.getElementById("weather-window-label").textContent = weather.analysis?.weather_window || "Assessing";
  document.getElementById("weather-source").textContent =
    `Kaynak: ${weather.source} | Durum: ${weather.source_status}${weather.last_updated ? ` | ${weather.last_updated}` : ""}`;

  const overviewMetrics = [
    ["Source health", weather.analysis?.source_health || "Izleniyor"],
    ["Weather window", `${weather.weather_window_score}/100`],
    ["Dispatch buffer", `${weather.dispatch_buffer}/100`],
    ["Redundancy", weather.redundancy?.mode || "normal"],
  ];
  document.getElementById("overview-metrics").innerHTML = overviewMetrics
    .map(([label, value]) => cardMarkup(label, value))
    .join("");

  document.getElementById("side-watchlist").innerHTML = (data.assessment.watch_items || [])
    .slice(0, 3)
    .map(
      (item) => `
        <div class="meta-card">
          <span>${item.title}</span>
          <strong>${item.value}</strong>
        </div>
      `
    )
    .join("");
}

function renderAssessment(assessment, weather) {
  const tone = assessment.ui?.risk_tone || "guarded";
  document.getElementById("hero").className = `hero panel ${toneClass(tone)}`;
  document.getElementById("confidence-card").className = `metric-card confidence ${confidenceClass(
    assessment.ui?.confidence_tone
  )}`;
  document.getElementById("risk-score").textContent = `${assessment.risk_score}/100`;
  document.getElementById("risk-band").textContent = assessment.risk_band;
  document.getElementById("summary").textContent = assessment.summary;
  document.getElementById("confidence").textContent = `${Math.round(assessment.confidence * 100)}%`;
  document.getElementById("dispatch-label").textContent = assessment.decision_support?.dispatch_label || "Assessing";
  document.getElementById("readiness-score").textContent = `${assessment.decision_support?.readiness_score || 0}/100`;
  setGauge(assessment.risk_score, tone);

  document.getElementById("module-scores").innerHTML = Object.entries(assessment.module_scores)
    .map(
      ([key, value]) => `
        <div class="score-card">
          <span>${prettyLabel(key)}</span>
          <strong>${value}</strong>
        </div>`
    )
    .join("");

  document.getElementById("pilot-state").innerHTML = Object.entries(assessment.pilot_state)
    .filter(([key]) => key.endsWith("_score"))
    .map(
      ([key, value]) => `
        <div class="pilot-card">
          <span>${prettyLabel(key)}</span>
          <strong>${value}</strong>
        </div>`
    )
    .join("");

  document.getElementById("phase-risk").innerHTML = Object.entries(assessment.phase_risk || {})
    .map(
      ([key, value]) => `
        <div class="score-card">
          <span>${prettyLabel(key)}</span>
          <strong>${value}</strong>
        </div>`
    )
    .join("");

  const decisionCards = [
    ["Dispatch label", assessment.decision_support?.dispatch_label || "Assessing"],
    ["Readiness", `${assessment.decision_support?.readiness_score || 0}/100`],
    ["Highest phase", toTitleCase(assessment.decision_support?.highest_phase || "inis")],
    ["Weather window", assessment.decision_support?.weather_window || weather.analysis?.weather_window || "Assessing"],
    ["Dispatch readiness", assessment.decision_support?.dispatch_readiness || weather.analysis?.dispatch_readiness || "Assessing"],
    ["Redundancy mode", assessment.decision_support?.redundancy_mode || weather.redundancy?.mode || "normal"],
  ];
  document.getElementById("decision-support").innerHTML = decisionCards
    .map(
      ([label, value]) => `
        <div class="decision-card">
          <span>${label}</span>
          <strong>${value}</strong>
        </div>`
    )
    .join("");

  document.getElementById("pilot-status").textContent = assessment.pilot_state.status_text;
  document.getElementById("recommendations").innerHTML = assessment.recommendations.map((item) => `<li>${item}</li>`).join("");
  document.getElementById("critical-flags").innerHTML = (assessment.critical_flags || [])
    .map((item) => `<li>${item}</li>`)
    .join("");
  document.getElementById("contributors").innerHTML = assessment.top_contributors
    .map((item) => `<li>${item.factor} | etki ${item.impact}</li>`)
    .join("");
  document.getElementById("rules").innerHTML = assessment.rules_triggered.map((item) => `<li>${item}</li>`).join("");
  document.getElementById("redundancy-notes").innerHTML = (weather.redundancy?.notes || ["Ek not yok"])
    .map((item) => `<li>${item}</li>`)
    .join("");
}

function togglePilotModal(show) {
  document.getElementById("pilot-modal").classList.toggle("hidden", !show);
}

function renderReports(weather) {
  const reports = [
    {
      title: "Kalkis METAR",
      station: weather.departure.station_name,
      raw: weather.departure.metar_raw,
      extra: `${weather.departure.flight_category} | ${weather.departure.conditions_tr} | ${weather.departure.data_mode}`,
    },
    {
      title: "Varis METAR",
      station: weather.arrival.station_name,
      raw: weather.arrival.metar_raw,
      extra: `${weather.arrival.flight_category} | ${weather.arrival.conditions_tr} | ${weather.arrival.data_mode}`,
    },
    {
      title: "Varis TAF",
      station: weather.arrival.station_name,
      raw: weather.arrival.taf_raw,
      extra: `Wind ${weather.arrival.wind_kt} kt | ceiling ${weather.arrival.ceiling_ft} ft`,
    },
    {
      title: "Alternate TAF",
      station: weather.alternate.station_name,
      raw: weather.alternate.taf_raw,
      extra: `Wind ${weather.alternate.wind_kt} kt | visibility ${weather.alternate.visibility_miles} sm`,
    },
  ];

  document.getElementById("reports-grid").innerHTML = reports
    .map(
      (report) => `
        <div class="report-card">
          <div class="report-head">
            <span>${report.title}</span>
            <strong>${report.station}</strong>
          </div>
          <p class="report-extra">${report.extra || "Ek bilgi yok"}</p>
          <pre>${report.raw || "Canli rapor bulunamadi."}</pre>
        </div>`
    )
    .join("");
}

function renderOverview(data) {
  state.overview = data;
  renderMeta(data);
  renderAssessment(data.assessment, data.weather);
  renderReports(data.weather);
  seedChat(data);
}

async function refreshOverview() {
  const data = await fetchJSON("/api/v1/overview");
  renderOverview(data);
}

async function updateAirports(event) {
  event.preventDefault();
  const status = document.getElementById("form-status");
  status.textContent = "Canli hava verisi getiriliyor...";
  try {
    const data = await fetchJSON("/api/v1/flight", {
      method: "POST",
      body: JSON.stringify({
        origin: document.getElementById("origin-input").value.trim().toUpperCase(),
        destination: document.getElementById("destination-input").value.trim().toUpperCase(),
        alternate: document.getElementById("alternate-input").value.trim().toUpperCase(),
      }),
    });
    renderOverview(data);
    status.textContent = "Havalimani secimi guncellendi.";
  } catch (error) {
    status.textContent = error.message;
  }
}

async function runScenario(scenario) {
  const result = await fetchJSON("/api/v1/simulate", {
    method: "POST",
    body: JSON.stringify({ scenario }),
  });
  renderAssessment(result.simulated, state.overview.weather);
  document.getElementById("risk-band").textContent = `${result.simulated.risk_band} | Senaryo`;
  document.getElementById("summary").textContent =
    `Senaryo farki: ${result.delta >= 0 ? "+" : ""}${result.delta}. ${result.simulated.summary}`;
  appendMessage(`Senaryo "${scenario}" uygulandi. Yeni risk ${result.simulated.risk_score}/100.`);
}

async function sendChat(question) {
  appendMessage(question, "user");
  const result = await fetchJSON("/api/v1/chat", {
    method: "POST",
    body: JSON.stringify({ question }),
  });
  appendMessage(result.answer);
  renderAIStatus(result.ai);
  if (result.suggested_questions) {
    renderQuestionChips(result.suggested_questions);
  }
  renderFollowupChips(result.followup_questions || []);
}

async function submitPilotCheck(event) {
  event.preventDefault();
  const status = document.getElementById("pilot-check-status");
  const form = event.currentTarget;
  const data = Object.fromEntries(new FormData(form).entries());
  status.textContent = "Pilot oz degerlendirmesi analiz ediliyor...";
  try {
    const payload = await fetchJSON("/api/v1/pilot-assessment", {
      method: "POST",
      body: JSON.stringify(data),
    });
    renderOverview(payload);
    status.textContent = "Pilot degerlendirmesi tamamlandi.";
    togglePilotModal(false);
    appendMessage("Pilot takip testi tamamlandi. Yeni insan faktoru skorlari sisteme islendi.");
  } catch (error) {
    status.textContent = error.message;
  }
}

function startAutoRefresh() {
  if (state.refreshTimer) {
    clearInterval(state.refreshTimer);
  }
  state.refreshTimer = setInterval(async () => {
    try {
      await refreshOverview();
    } catch (_) {
      // Sessiz gec; kullanici manuel yenileyebilir.
    }
  }, 120000);
}

async function init() {
  await refreshOverview();
  try {
    renderAIStatus(await fetchJSON("/api/v1/ai-status"));
  } catch (_) {
    renderAIStatus({ enabled: false, model: "bilinmiyor", mode: "status-unavailable" });
  }
  document.getElementById("airport-form").addEventListener("submit", updateAirports);
  document.getElementById("open-pilot-check").addEventListener("click", () => togglePilotModal(true));
  document.getElementById("close-pilot-check").addEventListener("click", () => togglePilotModal(false));
  document.getElementById("pilot-check-form").addEventListener("submit", submitPilotCheck);
  document.querySelectorAll("[data-scenario]").forEach((button) => {
    button.addEventListener("click", () => runScenario(button.dataset.scenario));
  });
  document.getElementById("chat-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const input = document.getElementById("chat-input");
    const question = input.value.trim();
    if (!question) return;
    input.value = "";
    await sendChat(question);
  });
  startAutoRefresh();
}

init();
