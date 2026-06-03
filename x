FDSS PROJECT MASTER GUIDE (FILE NAME: x)
Version: 2026-05-24
Path: C:\Users\bedry\Desktop\proje1\x

PURPOSE OF THIS FILE
This file is a full technical guide for understanding, maintaining, and rebuilding this project from scratch.
It is written as a README++ and report source text.
You can copy sections directly into your formal report.

==================================================
1) PROJECT SUMMARY
==================================================
Project name: FDSS (Flight Decision Support System)
Type: Local web application (Python backend + HTML/CSS/JS frontend)
Main goal: Calculate operational flight risk by combining weather, aircraft, human factors, and operations data.

Core capabilities:
- Live aviation weather ingestion from AviationWeather.gov (METAR, TAF, AIRSIGMET)
- Risk scoring engine (0-100)
- Scenario simulation (what-if)
- Pilot self-assessment integration
- Chat-based decision support (rule-based + optional Gemini LLM)
- Single-page dashboard UI

Run target:
- Local host: http://127.0.0.1:8765

==================================================
2) FOLDER AND FILE MAP (WHAT EACH FILE DOES)
==================================================
Root:
- run.py
  Bootstraps a local .venv if missing, then runs server and opens browser.
- run_fdss.bat
  Windows one-click starter: runs `py run.py`.
- requirements.txt
  Dependency list (very large; includes many libs not required by current runtime path).
- README.md
  Report-template aligned project documentation.
- .gitignore
  Ignores `.venv`, `__pycache__`, `*.pyc`, `.env`, `fdss.db`.
- Yazilim_Muhendisligi_Donem_Projesi_Rapor_Formati.docx
  Report format template.

app/:
- __init__.py
  Package marker.

- server.py
  Main HTTP server and API router.
  Uses `ThreadingHTTPServer` + custom `BaseHTTPRequestHandler`.
  Hosts API + static frontend files.

app/core/:
- __init__.py
  Package marker.
- sample_data.py
  Baseline in-memory state (flight/weather/aircraft/human/operations).
- llm_config.py
  Reads environment variables for Gemini integration:
  - FDSS_GEMINI_API_KEY
  - FDSS_GEMINI_MODEL (default gemini-2.5-flash)
- database.py
  SQLAlchemy engine/session/base setup for sqlite db file `fdss.db`.

app/models/:
- __init__.py
- orm_models.py
  SQLAlchemy entities:
  - FlightSession
  - RiskAssessment
  - PilotAssessmentLog
  - ChatLog
  Includes 1-N relationships from FlightSession.

app/repositories/:
- __init__.py
- base_repository.py
  Generic CRUD repository on SQLAlchemy Session.

app/services/:
- __init__.py
- weather_service.py
  External weather API client + parse + scoring + resilience/caching.
- risk_engine.py
  Main risk computation, risk banding, flags, recommendations, phase risk.
- scenario_engine.py
  Applies scenario mutations to current state (weather/fatigue/system/all).
- pilot_assessment_service.py
  Validates pilot answers (1-5) and derives fatigue/stress/load/decision risk.
- chat_engine.py
  Intent-based answer routing using current assessment/state.
- gemini_service.py
  Optional call to Gemini API for enhanced JSON answer.
- test_engine.py
  Ad-hoc unittest file (currently import path is incorrect; see Known Issues).

frontend/:
- index.html
  SPA layout; sections for risk cards, mission brief, chat, pilot modal, scenarios.
- assets/app.js
  Client logic: fetch API, render cards, handle forms/chat/scenarios, auto-refresh.
- assets/styles.css
  UI styling.

==================================================
3) RUNTIME ARCHITECTURE AND DATA FLOW
==================================================
Flow:
1. Browser loads `/` -> server returns `frontend/index.html`.
2. JS calls `GET /api/v1/overview`.
3. Server refreshes weather -> syncs derived state -> runs risk engine -> returns payload.
4. Frontend renders metrics/cards/lists.
5. User actions:
   - Change airports -> `POST /api/v1/flight`
   - Run scenario -> `POST /api/v1/simulate`
   - Pilot check -> `POST /api/v1/pilot-assessment`
   - Ask AI -> `POST /api/v1/chat`
6. Periodic auto refresh every 120 seconds.

Server execution model:
- `FDSSApplication` singleton (`APP`) keeps mutable in-memory state.
- Thread safety via `threading.RLock` in each mutation/read endpoint path.
- Weather is refreshed before most assessments.

==================================================
4) API CONTRACT (CURRENT)
==================================================
GET /api/v1/overview
- Returns combined payload:
  - flight
  - weather
  - aircraft
  - operations
  - assessment

GET /api/v1/assess
- Returns only risk assessment object.

GET /api/v1/health
- Returns service health metadata:
  - status: ok
  - service: fdss
  - version: FDSS/2.0

POST /api/v1/flight
Request JSON example:
{
  "origin": "LTFM",
  "destination": "LTAC",
  "alternate": "LTAI"
}
Behavior:
- Validates ICAO codes (4 alphabetic chars)
- Validates via weather availability (live or cache)
- Updates route and phase
- Refreshes weather and returns overview payload

POST /api/v1/simulate
Request:
{ "scenario": "weather_worse" }
Supported scenario keys:
- weather_worse
- fatigue_higher
- system_failure
- all_risks
Response includes baseline assessment, simulated assessment, score delta, updated_state subset.

POST /api/v1/pilot-assessment
Request fields (all 1-5 integers):
- sleep_quality
- alertness
- stress
- workload
- confidence
- emotional_state
Behavior:
- strict validation added (ValueError if missing/invalid/out-of-range)
- saves result into `state.human_factors.pilot_check`
- re-syncs derived human scores
- returns full overview payload

POST /api/v1/chat
Request:
{ "question": "Dispatch karari ne?" }
Response:
- answer
- supporting_factors
- recommended_actions
- critical_flags
- phase_risk
- suggested_questions
- followup_questions

==================================================
5) CORE BUSINESS LOGIC DETAILS
==================================================
5.1 Weather service (weather_service.py)
Responsibilities:
- Pull METAR/TAF by ICAO
- Pull AIRSIGMET list
- Cache external responses with TTL and stale fallback
- Build weather summary object with computed metrics

Caching strategy:
- cache_ttl_seconds = 600
- max_stale_seconds = 3600
If fresh fetch fails and stale cache exists in stale window, stale data is returned.

Important computed metrics:
- turbulence_level
- wind_component
- visibility_score
- storm_risk
- weather_window_score
- dispatch_buffer
- source_status: live | partial | cached | degraded
- redundancy.mode: normal | soft-fallback | stale-cache | degraded

Airport validation:
- Input normalized to upper-case
- Must be exactly 4 letters
- Requires live or cached METAR/TAF/memory entry

5.2 State synchronization (FDSSApplication._sync_derived_state)
Derived fields updated from weather + aircraft + human data:
- operations.delay_probability
- operations.airport_congestion
- operations.slot_pressure
- operations.alternate_viability
- human.fatigue_level
- human.stress_level
- human.workload_level
- human.decision_confidence

If pilot_check has decision_risk_score > 0:
- Blend system and pilot scores with `_blend_score`:
  blended = round(current*0.55 + incoming*0.45)
- Merge behavior flags.

5.3 Risk engine (risk_engine.py)
Main method: `assess(state)`
Produces:
- risk_score (0-100)
- risk_band: Dusuk | Izlemeli | Artmis | Yuksek | Kritik
- confidence
- module_scores (weather/aircraft/human/ops/route)
- pilot_state
- top_contributors
- rules_triggered
- recommendations
- summary
- critical_flags
- phase_risk
- decision_support
- watch_items
- ui tones

Weighted base score:
- weather 0.34
- aircraft 0.18
- human 0.20
- operations 0.14
- route 0.14

Additional modifiers include:
- bad weather + bad human factors
- IFR/LIFR at arrival/alternate
- low decision confidence
- multiple system warnings
- cached/degraded weather source

5.4 Scenario engine (scenario_engine.py)
Mutates deep-copied state according to scenario:
- weather_worse: +storm/+turbulence/-visibility/+delay
- fatigue_higher: +fatigue/+stress/+workload/-confidence
- system_failure: -engine_health/-fuel_margin +warning +dispatch caution
- all_risks: sequentially applies all scenarios

5.5 Pilot assessment service (pilot_assessment_service.py)
Input validation:
- each field parsed to int
- must be between 1 and 5

Derived outputs:
- fatigue_score
- stress_score
- cognitive_load_score
- decision_risk_score
- status_text
- flags
- recommendations

5.6 Chat engine (chat_engine.py)
Intent matching by keyword buckets.
Handles topics:
- safety
- dispatch
- deep analysis
- cause explanation
- data quality/redundancy
- SIGMET
- METAR/TAF (dep/arr/alt/all)
- alternate viability
- phase risk
- critical flags
- delay
- pilot status
- wind
- recommendations
Fallback answer always includes risk score, band, top factors, key recommendation.

Gemini enhancement path:
- If FDSS_GEMINI_API_KEY exists, GeminiService attempts JSON response generation.
- If call/parsing fails, deterministic local answer is used.

==================================================
6) FRONTEND BEHAVIOR
==================================================
frontend/index.html + frontend/assets/app.js

Main JS functions:
- fetchJSON(): API wrapper with error handling
- refreshOverview(): calls /overview and renders everything
- updateAirports(): POST /flight
- runScenario(): POST /simulate
- submitPilotCheck(): POST /pilot-assessment
- sendChat(): POST /chat
- startAutoRefresh(): 2-minute polling

Rendering blocks:
- Hero: risk score/band/confidence/dispatch
- Mission brief/meta cards
- Route intelligence card
- Recommendations list
- Pilot state and decision support
- Module scores + phase risk
- Critical flags/contributors/rules
- Live METAR/TAF cards
- Chat with suggested/follow-up question chips

==================================================
7) DATABASE/ORM STATUS
==================================================
Current app flow is in-memory for runtime assessment state.
SQLAlchemy files are prepared but not actively wired into API request paths.

Prepared DB components:
- sqlite db path: `fdss.db`
- engine/session in app/core/database.py
- entities in app/models/orm_models.py
- generic repository in app/repositories/base_repository.py

To activate persistent logging:
1. Call `init_db()` at startup.
2. Create session per request or service scope.
3. Write assessments/chat/pilot checks into entity tables.
4. Add migration tool (Alembic).

==================================================
8) SECURITY, RESILIENCE, AND QUALITY
==================================================
Implemented hardening:
- Static file path traversal blocked in `server.py` by resolved-path parent check.
- Input validation for pilot assessment fields (1..5).
- Weather service resilient fallback via stale cache.
- Lock-protected state mutations.

Operational quality notes:
- Health endpoint exists for monitor/ping.
- JSON responses use UTF-8 and `ensure_ascii=False`.
- Unknown routes return 404 JSON.

==================================================
9) KNOWN ISSUES / TECH DEBT
==================================================
1. app/services contains nested `.git` directory.
   - This is unusual and can cause confusion in repo operations and tooling.
   - Recommendation: remove nested git metadata unless intentionally used as submodule.

2. app/services/test_engine.py import is wrong for package execution.
   - Current: `from risk_engine import FDSSEngine`
   - Should be package import style (for this repo layout):
     `from app.services.risk_engine import FDSSEngine`

3. requirements.txt is much broader than runtime needs.
   - Potential cleanup: minimal requirements profile for this app.

4. ORM layer not integrated into live API paths.
   - Persistence is prepared but not currently active.

==================================================
10) HOW TO REBUILD THIS PROJECT FROM SCRATCH
==================================================
Step 1: Project skeleton
- Create folders:
  - app/core
  - app/models
  - app/repositories
  - app/services
  - frontend/assets
- Add `__init__.py` files for packages.

Step 2: Baseline state
- Implement `sample_data.py` with initial nested dict:
  - flight/weather/aircraft/human_factors/operations.

Step 3: Weather integration
- Implement AviationWeather API client with:
  - METAR, TAF, AIRSIGMET endpoints
  - request timeout + parse + error handling
  - cache TTL and stale policy
  - station summary and risk metrics

Step 4: Risk engine
- Implement module scoring methods and weighted total.
- Add modifiers, risk band, recommendations, critical flags, phase risk.
- Return UI tones and summary text.

Step 5: Scenario engine
- Implement what-if mutations on deep copy state.

Step 6: Pilot assessment engine
- Add strict 1..5 validation and score equations.

Step 7: Chat engine
- Add keyword intent routing with deterministic answers.
- Optional Gemini integration with safe fallback.

Step 8: HTTP server
- Implement endpoints listed in section 4.
- Add static file serving for frontend.
- Add path traversal check.
- Add health endpoint.

Step 9: Frontend
- Build dashboard layout.
- Implement API fetch/render handlers in JS.
- Implement forms, scenario actions, modal, chat, auto-refresh.

Step 10: Runner
- Add `run.py` with venv bootstrap and server launcher.
- Add `run_fdss.bat` for one-click local start.

Step 11: Persistence (optional but recommended)
- Wire SQLAlchemy sessions and entities into API flows.
- Persist risk assessment snapshots and chat logs.

Step 12: Test and harden
- Add pytest/unittest for:
  - ICAO validation
  - risk band boundaries
  - pilot input validation
  - fallback behavior on weather API failure

==================================================
11) EXACT COMMANDS FOR LOCAL RUN
==================================================
Windows quick start:
- run_fdss.bat

Alternative:
- py run.py

If needed manually:
- py -m venv .venv
- .\.venv\Scripts\python.exe run.py

Open:
- http://127.0.0.1:8765

==================================================
12) REPORT WRITING SHORTCUTS (COPY READY)
==================================================
Use this project to fill report sections:
- Project aim: AI-assisted operational risk decision support.
- Functional requirements: API endpoints + scenario + pilot check + chat.
- Non-functional requirements: resilience, security hardening, response stability.
- Architecture: layered modular backend + SPA frontend.
- Design patterns: service layer, repository base, fallback strategy.
- ORM: SQLAlchemy entities and prepared session management.
- Testing: present current smoke checks + target unit test plan.

==================================================
13) CHANGE LOG RELEVANT TO CURRENT REVISION
==================================================
Recent improvements applied in this workspace:
- Added endpoint: GET /api/v1/health
- Added static path traversal protection
- Added strict pilot assessment input validation
- Added `fdss.db` to .gitignore
- Removed empty noise file under app/services
- Updated README to align with report template

END OF FILE
