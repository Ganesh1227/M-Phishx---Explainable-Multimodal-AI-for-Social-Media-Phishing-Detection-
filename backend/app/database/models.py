import datetime
from sqlalchemy import (
    Column, Integer, String, Float, DateTime, ForeignKey, Text, Boolean
)
from sqlalchemy.orm import relationship
from app.database.connection import Base


class Analysis(Base):
    __tablename__ = "analyses"

    id = Column(Integer, primary_key=True, index=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    model_version = Column(String(64))
    final_risk = Column(Float)
    classification = Column(String(32))  # LOW_RISK / MEDIUM_RISK / HIGH_RISK
    is_demo = Column(Boolean, default=False)  # True if produced via /api/analyze demo mode

    profile_analysis = relationship("ProfileAnalysis", back_populates="analysis", uselist=False, cascade="all, delete-orphan")
    message_analysis = relationship("MessageAnalysis", back_populates="analysis", uselist=False, cascade="all, delete-orphan")
    url_analysis = relationship("URLAnalysis", back_populates="analysis", uselist=False, cascade="all, delete-orphan")
    explanations = relationship("Explanation", back_populates="analysis", cascade="all, delete-orphan")


class ProfileAnalysis(Base):
    __tablename__ = "profile_analysis"

    id = Column(Integer, primary_key=True, index=True)
    analysis_id = Column(Integer, ForeignKey("analyses.id"))
    profile_risk = Column(Float)
    prediction = Column(String(32))
    raw_features_json = Column(Text)
    username = Column(String(64))  # for History search only (Section 20)
    is_demo = Column(Boolean, default=False)

    analysis = relationship("Analysis", back_populates="profile_analysis")


class MessageAnalysis(Base):
    __tablename__ = "message_analysis"

    id = Column(Integer, primary_key=True, index=True)
    analysis_id = Column(Integer, ForeignKey("analyses.id"))
    message_risk = Column(Float)
    prediction = Column(String(32))
    raw_features_json = Column(Text)
    message_text = Column(String(256))  # truncated, for History search only (Section 20)
    is_demo = Column(Boolean, default=False)

    analysis = relationship("Analysis", back_populates="message_analysis")


class URLAnalysis(Base):
    __tablename__ = "url_analysis"

    id = Column(Integer, primary_key=True, index=True)
    analysis_id = Column(Integer, ForeignKey("analyses.id"))
    url_risk = Column(Float)
    prediction = Column(String(32))
    raw_features_json = Column(Text)
    url_text = Column(String(512))  # truncated, for History search only (Section 20)
    is_demo = Column(Boolean, default=False)

    analysis = relationship("Analysis", back_populates="url_analysis")


class Explanation(Base):
    __tablename__ = "explanations"

    id = Column(Integer, primary_key=True, index=True)
    analysis_id = Column(Integer, ForeignKey("analyses.id"))
    modality = Column(String(32))  # profile / message / url / fusion
    feature = Column(String(128))
    contribution = Column(Float)
    explanation_text = Column(Text)

    analysis = relationship("Analysis", back_populates="explanations")


class ModelVersion(Base):
    __tablename__ = "model_versions"

    id = Column(Integer, primary_key=True, index=True)
    model_name = Column(String(64))
    version = Column(String(32))
    trained_at = Column(DateTime, default=datetime.datetime.utcnow)
    dataset_name = Column(String(128))
    metrics_json = Column(Text)  # actual computed metrics only, JSON-encoded
    is_demo = Column(Boolean, default=False)
