# database/models.py
from datetime import datetime

from sqlalchemy import (
    Column,
    Integer,
    String,
    Float,
    DateTime,
    ForeignKey,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()


class Skill(Base):
    __tablename__ = "skills"

    id = Column(Integer, primary_key=True)
    name = Column(String(255), unique=True, index=True)
    category = Column(String(255), index=True)   # e.g. "AI", "Cloud"
    description = Column(Text, nullable=True)


class RawSignal(Base):
    __tablename__ = "raw_signals"

    id = Column(Integer, primary_key=True)
    source = Column(String(100), index=True)  # 'github', 'reddit', 'news', 'job_board'
    external_id = Column(String(255), index=True)
    title = Column(Text)
    text = Column(Text)
    url = Column(Text)
    industry = Column(String(100), index=True)   # 'technology', 'finance', etc.
    created_at = Column(DateTime, default=datetime.utcnow)

    __table_args__ = (
        UniqueConstraint("source", "external_id", name="uix_source_external_id"),
    )


class SkillSignal(Base):
    __tablename__ = "skill_signals"

    id = Column(Integer, primary_key=True)
    skill_id = Column(Integer, ForeignKey("skills.id"))
    raw_signal_id = Column(Integer, ForeignKey("raw_signals.id"))
    weight = Column(Float, default=1.0)
    timestamp = Column(DateTime, default=datetime.utcnow)

    skill = relationship("Skill")
    raw_signal = relationship("RawSignal")


class SkillForecast(Base):
    __tablename__ = "skill_forecasts"

    id = Column(Integer, primary_key=True)
    skill_id = Column(Integer, ForeignKey("skills.id"), index=True)
    horizon_months = Column(Integer)    # 6, 9, 12
    predicted_demand = Column(Float)
    confidence = Column(Float)
    generated_at = Column(DateTime, default=datetime.utcnow)

    skill = relationship("Skill")


class CurriculumItem(Base):
    __tablename__ = "curriculum_items"

    id = Column(Integer, primary_key=True)
    title = Column(String(255))
    provider = Column(String(255))     # internal, Coursera, etc.
    url = Column(Text)
    difficulty = Column(String(50))    # beginner/intermediate/advanced


class SkillCurriculumLink(Base):
    __tablename__ = "skill_curriculum"

    id = Column(Integer, primary_key=True)
    skill_id = Column(Integer, ForeignKey("skills.id"))
    curriculum_id = Column(Integer, ForeignKey("curriculum_items.id"))

    skill = relationship("Skill")
    curriculum_item = relationship("CurriculumItem")
