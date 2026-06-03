from __future__ import annotations

import json
import mimetypes
import threading
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from app.core.sample_data import get_baseline_state
from app.services.chat_engine import ChatEngine
from app.services.pilot_assessment_service import PilotAssessmentService
from app.services.risk_engine import FDSSEngine
from app.services.scenario_engine import ScenarioEngine
from app.services.weather_service import AviationWeatherService


ROOT = Path(__file__).resolve().parent.parent
FRONTEND_DIR = ROOT / "frontend"


def _blend_score(current: int, incoming: int) -> int:
    return int(round(current * 0.55 + incoming * 0.45))


class FDSSApplication:
    def __init__(self) -> None:
        self._lock = threading.RLock()
        self.state = get_baseline_state()
        self.risk_engine = FDSSEngine()
        self.scenario_engine = ScenarioEngine()
        self.chat_engine = ChatEngine()
        self.pilot_assessment_service = PilotAssessmentService()
        self.weather_service = AviationWeatherService()

    def _refresh_weather(self) -> None:
        weather = self.weather_service.build_weather(self.state)
        self.state["weather"] = weather
        self._sync_derived_state()

    def _sync_derived_state(self) -> None:
        weather = self.state["weather"]
        ops = self.state["operations"]
        human = self.state["human_factors"]
        pilot_check = human.get("pilot_check", {})

        category_penalty = {"VFR": 0, "MVFR": 14, "IFR": 28, "LIFR": 42}
        dep_penalty = category_penalty.get(weather["departure"]["flight_category"], 10)
        arr_penalty = category_penalty.get(weather["arrival"]["flight_category"], 10)
        alt_penalty = category_penalty.get(weather["alternate"]["flight_category"], 10)
        system_warning_count = len(self.state["aircraft"]["system_warnings"])
        sigmet_count = len(weather["sigmets"])

        ops["delay_probability"] = min(
            100,
            round(
                14
                + weather["storm_risk"] * 0.38
                + weather["wind_component"] * 0.18
                + dep_penalty * 0.42
                + arr_penalty * 0.35
            ),
        )
        ops["airport_congestion"] = min(
            100,
            round(22 + ops["delay_probability"] * 0.52 + dep_penalty * 0.28 + arr_penalty * 0.2),
        )
        ops["slot_pressure"] = min(100, round(18 + ops["delay_probability"] * 0.60 + dep_penalty * 0.18))
        ops["alternate_viability"] = max(
            12,
            round(100 - alt_penalty * 1.1 - weather["storm_risk"] * 0.22 - weather["wind_component"] * 0.10),
        )

        duty_factor = min(100, round((human["duty_hours"] / 14) * 100))
        awake_factor = min(100, round((human["time_awake_hours"] / 18) * 100))
        human["fatigue_level"] = min(100, round(duty_factor * 0.55 + awake_factor * 0.30 + human["circadian_penalty"] * 0.15))
        human["stress_level"] = min(
            100,
            round(
                24
                + weather["storm_risk"] * 0.22
                + weather["wind_component"] * 0.12
                + arr_penalty * 0.32
                + system_warning_count * 7
            ),
        )
        human["workload_level"] = min(
            100,
            round(28 + dep_penalty * 0.20 + arr_penalty * 0.40 + sigmet_count * 10 + system_warning_count * 6),
        )
        human["decision_confidence"] = max(
            15,
            round(96 - human["fatigue_level"] * 0.28 - human["stress_level"] * 0.24 - human["workload_level"] * 0.18),
        )

        if pilot_check and pilot_check.get("decision_risk_score", 0) > 0:
            human["fatigue_level"] = _blend_score(human["fatigue_level"], pilot_check.get("fatigue_score", 0))
            human["stress_level"] = _blend_score(human["stress_level"], pilot_check.get("stress_score", 0))
            human["workload_level"] = _blend_score(
                human["workload_level"], pilot_check.get("cognitive_load_score", 0)
            )
            human["decision_confidence"] = max(
                15,
                round(human["decision_confidence"] * 0.5 + (100 - pilot_check.get("decision_risk_score", 0)) * 0.5),
            )
            human["behavior_flags"] = list(dict.fromkeys(human["behavior_flags"] + pilot_check.get("flags", [])))[:6]

    def _payload(self) -> dict:
        assessment = self.risk_engine.assess(self.state)
        return {
            "flight": self.state["flight"],
            "weather": self.state["weather"],
            "aircraft": self.state["aircraft"],
            "operations": self.state["operations"],
            "assessment": assessment,
        }

    def overview(self) -> dict:
        with self._lock:
            self._refresh_weather()
            return self._payload()

    def assess(self) -> dict:
        with self._lock:
            self._refresh_weather()
            return self.risk_engine.assess(self.state)

    def update_flight(self, payload: dict) -> dict:
        with self._lock:
            origin = self.weather_service.validate_airport(payload.get("origin", self.state["flight"]["origin"]))
            destination = self.weather_service.validate_airport(
                payload.get("destination", self.state["flight"]["destination"])
            )
            alternate = self.weather_service.validate_airport(payload.get("alternate", self.state["flight"]["alternate"]))

            self.state["flight"]["origin"] = origin["icao"]
            self.state["flight"]["destination"] = destination["icao"]
            self.state["flight"]["alternate"] = alternate["icao"]
            self.state["flight"]["route"] = [origin["icao"], destination["icao"]]
            self.state["flight"]["phase"] = "Planlama"
            self._refresh_weather()
            return self._payload()

    def simulate(self, scenario: str) -> dict:
        with self._lock:
            self._refresh_weather()
            baseline_assessment = self.risk_engine.assess(self.state)
            scenario_state = self.scenario_engine.apply(self.state, scenario)
            scenario_assessment = self.risk_engine.assess(scenario_state)
            return {
                "scenario": scenario,
                "baseline": baseline_assessment,
                "simulated": scenario_assessment,
                "delta": scenario_assessment["risk_score"] - baseline_assessment["risk_score"],
                "updated_state": {
                    "weather": scenario_state["weather"],
                    "aircraft": scenario_state["aircraft"],
                    "human_factors": scenario_state["human_factors"],
                    "operations": scenario_state["operations"],
                },
            }

    def assess_pilot(self, payload: dict) -> dict:
        with self._lock:
            self._refresh_weather()
            result = self.pilot_assessment_service.assess(payload)
            self.state["human_factors"]["pilot_check"] = result
            self._sync_derived_state()
            return self._payload()

    def chat(self, question: str) -> dict:
        with self._lock:
            self._refresh_weather()
            assessment = self.risk_engine.assess(self.state)
            return self.chat_engine.answer(question, assessment, self.state)

    def ai_status(self) -> dict:
        with self._lock:
            return self.chat_engine.status()


APP = FDSSApplication()


class FDSSRequestHandler(BaseHTTPRequestHandler):
    server_version = "FDSS/2.0"

    def do_GET(self) -> None:  # noqa: N802
        path = urlparse(self.path).path

        if path == "/api/v1/overview":
            self._json_response(APP.overview())
            return
        if path == "/api/v1/assess":
            self._json_response(APP.assess())
            return
        if path == "/api/v1/health":
            self._json_response(
                {
                    "status": "ok",
                    "service": "fdss",
                    "version": self.server_version,
                    "ai": APP.ai_status(),
                }
            )
            return
        if path == "/api/v1/ai-status":
            self._json_response(APP.ai_status())
            return

        self._serve_static(path)

    def do_POST(self) -> None:  # noqa: N802
        path = urlparse(self.path).path
        payload = self._read_json()

        try:
            if path == "/api/v1/simulate":
                self._json_response(APP.simulate(payload.get("scenario", "weather_worse")))
                return
            if path == "/api/v1/chat":
                self._json_response(APP.chat(payload.get("question", "")))
                return
            if path == "/api/v1/flight":
                self._json_response(APP.update_flight(payload))
                return
            if path == "/api/v1/pilot-assessment":
                self._json_response(APP.assess_pilot(payload))
                return
        except ValueError as exc:
            self._json_response({"error": str(exc)}, status=HTTPStatus.BAD_REQUEST)
            return

        self._json_response({"error": "Bulunamadi"}, status=HTTPStatus.NOT_FOUND)

    def log_message(self, format: str, *args) -> None:  # noqa: A003
        return

    def _serve_static(self, path: str) -> None:
        if path in {"/", ""}:
            target = (FRONTEND_DIR / "index.html").resolve()
        else:
            target = (FRONTEND_DIR / path.lstrip("/")).resolve()

        if FRONTEND_DIR.resolve() not in target.parents and target != FRONTEND_DIR.resolve():
            self._json_response({"error": "Bulunamadi"}, status=HTTPStatus.NOT_FOUND)
            return

        if not target.exists() or not target.is_file():
            self._json_response({"error": "Bulunamadi"}, status=HTTPStatus.NOT_FOUND)
            return

        mime_type, _ = mimetypes.guess_type(target.name)
        content_type = mime_type or "application/octet-stream"
        content = target.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def _read_json(self) -> dict:
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length) if length else b"{}"
        try:
            return json.loads(raw.decode("utf-8"))
        except json.JSONDecodeError:
            return {}

    def _json_response(self, payload: dict, status: HTTPStatus = HTTPStatus.OK) -> None:
        content = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)


def run_server(host: str = "127.0.0.1", port: int = 8765) -> None:
    server = ThreadingHTTPServer((host, port), FDSSRequestHandler)
    print(f"FDSS calisiyor: http://{host}:{port}")
    print("Cikmak icin Ctrl+C")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
