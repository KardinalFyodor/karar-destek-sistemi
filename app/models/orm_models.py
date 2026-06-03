from __future__ import annotations

import datetime

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from app.core.database import Base


class FlightSession(Base):
    """Bir ucus planlama oturumunu temsil eder. (1-N: RiskAssessment, PilotAssessmentLog, ChatLog)"""

    __tablename__ = "flight_sessions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    session_id = Column(String(64), unique=True, nullable=False, index=True)
    origin = Column(String(4), nullable=False)
    destination = Column(String(4), nullable=False)
    alternate = Column(String(4), nullable=False)
    aircraft_type = Column(String(32), nullable=True)
    phase = Column(String(32), nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(
        DateTime,
        default=datetime.datetime.utcnow,
        onupdate=datetime.datetime.utcnow,
    )

    # 1-N iliskileri
    risk_assessments = relationship(
        "RiskAssessment",
        back_populates="flight_session",
        cascade="all, delete-orphan",
    )
    pilot_assessments = relationship(
        "PilotAssessmentLog",
        back_populates="flight_session",
        cascade="all, delete-orphan",
    )
    chat_logs = relationship(
        "ChatLog",
        back_populates="flight_session",
        cascade="all, delete-orphan",
    )

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "session_id": self.session_id,
            "origin": self.origin,
            "destination": self.destination,
            "alternate": self.alternate,
            "aircraft_type": self.aircraft_type,
            "phase": self.phase,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class RiskAssessment(Base):
    """Risk degerlendirme sonuclarini loglar."""

    __tablename__ = "risk_assessments"

    id = Column(Integer, primary_key=True, autoincrement=True)
    flight_session_id = Column(
        Integer, ForeignKey("flight_sessions.id"), nullable=False, index=True
    )
    risk_score = Column(Integer, nullable=False)
    risk_band = Column(String(32), nullable=True)
    weather_score = Column(Integer, nullable=True)
    human_score = Column(Integer, nullable=True)
    ops_score = Column(Integer, nullable=True)
    dispatch_label = Column(String(64), nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    flight_session = relationship("FlightSession", back_populates="risk_assessments")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "flight_session_id": self.flight_session_id,
            "risk_score": self.risk_score,
            "risk_band": self.risk_band,
            "weather_score": self.weather_score,
            "human_score": self.human_score,
            "ops_score": self.ops_score,
            "dispatch_label": self.dispatch_label,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class PilotAssessmentLog(Base):
    """Pilot oz-degerlendirme sonuclarini loglar."""

    __tablename__ = "pilot_assessment_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    flight_session_id = Column(
        Integer, ForeignKey("flight_sessions.id"), nullable=False, index=True
    )
    fatigue_score = Column(Integer, nullable=True)
    stress_score = Column(Integer, nullable=True)
    cognitive_load_score = Column(Integer, nullable=True)
    decision_risk_score = Column(Integer, nullable=True)
    status_text = Column(String(256), nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    flight_session = relationship("FlightSession", back_populates="pilot_assessments")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "flight_session_id": self.flight_session_id,
            "fatigue_score": self.fatigue_score,
            "stress_score": self.stress_score,
            "cognitive_load_score": self.cognitive_load_score,
            "decision_risk_score": self.decision_risk_score,
            "status_text": self.status_text,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class ChatLog(Base):
    """Chat etkilesimlerini loglar."""

    __tablename__ = "chat_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    flight_session_id = Column(
        Integer, ForeignKey("flight_sessions.id"), nullable=False, index=True
    )
    question = Column(Text, nullable=False)
    answer = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    flight_session = relationship("FlightSession", back_populates="chat_logs")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "flight_session_id": self.flight_session_id,
            "question": self.question,
            "answer": self.answer,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
