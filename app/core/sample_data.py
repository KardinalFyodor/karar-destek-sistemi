from __future__ import annotations

from copy import deepcopy


BASELINE_STATE = {
    "flight": {
        "flight_id": "FDSS-TR-2026",
        "callsign": "TC-OPS01",
        "origin": "LTFM",
        "destination": "LTAC",
        "alternate": "LTAI",
        "aircraft_type": "A320neo",
        "route": ["LTFM", "LTAC"],
        "departure_time": "2026-03-19T14:20:00+03:00",
        "eta": "2026-03-19T15:35:00+03:00",
        "phase": "Planlama",
    },
    "weather": {
        "source": "AviationWeather.gov",
        "source_status": "hazirlaniyor",
        "last_updated": "",
        "wx_summary": "Canli hava verisi yukleniyor.",
        "turbulence_level": 25,
        "wind_component": 20,
        "visibility_score": 80,
        "storm_risk": 20,
        "sigmets": [],
        "departure": {
            "icao": "LTFM",
            "station_name": "Istanbul Havalimani",
            "metar_raw": "",
            "taf_raw": "",
            "flight_category": "Bilinmiyor",
        },
        "arrival": {
            "icao": "LTAC",
            "station_name": "Ankara Esenboga",
            "metar_raw": "",
            "taf_raw": "",
            "flight_category": "Bilinmiyor",
        },
        "alternate": {
            "icao": "LTAI",
            "station_name": "Antalya",
            "metar_raw": "",
            "taf_raw": "",
            "flight_category": "Bilinmiyor",
        },
    },
    "aircraft": {
        "engine_health": 88,
        "fuel_level": 74,
        "fuel_margin": 58,
        "system_warnings": ["PACK_1_DEGRADED"],
        "dispatch_status": "Kontrollu serbest",
    },
    "human_factors": {
        "duty_hours": 10.8,
        "time_awake_hours": 14.1,
        "circadian_penalty": 58,
        "stress_level": 61,
        "workload_level": 68,
        "fatigue_level": 73,
        "decision_confidence": 44,
        "behavior_flags": [
            "Hava nedeniyle plan tekrar gozden gecirildi",
            "Briefing karmasikligi orta-yuksek seviyede",
        ],
        "pilot_check": {
            "fatigue_score": 0,
            "stress_score": 0,
            "cognitive_load_score": 0,
            "decision_risk_score": 0,
            "status_text": "Pilot oz-degerlendirmesi henuz yapilmadi.",
            "flags": [],
            "recommendations": [],
        },
    },
    "operations": {
        "airport_congestion": 64,
        "delay_probability": 57,
        "notams": [
            "Meydan kapasitesi ve taksi akisinda gecikme riski bulunabilir",
            "Kalkis oncesi slot teyidi onerilir",
        ],
        "slot_pressure": 52,
        "alternate_viability": 78,
    },
}


def get_baseline_state() -> dict:
    return deepcopy(BASELINE_STATE)
