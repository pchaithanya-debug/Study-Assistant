from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text, Boolean, Float
from sqlalchemy.orm import relationship
from .user import now
from ..core.database import Base


class StudyPlan(Base):
    __tablename__ = "study_plans"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    title = Column(String(255), default="My Study Plan")
    start_date = Column(String(10), default="")
    end_date = Column(String(10), default="")
    status = Column(String(20), default="active")
    created_at = Column(DateTime, default=now)

    user = relationship("User", back_populates="study_plans")
    tasks = relationship("StudyTask", back_populates="plan", cascade="all, delete-orphan")


class StudyTask(Base):
    __tablename__ = "study_tasks"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    plan_id = Column(Integer, ForeignKey("study_plans.id", ondelete="CASCADE"), index=True, nullable=False)
    title = Column(String(255), nullable=False)
    subject_id = Column(Integer, ForeignKey("subjects.id", ondelete="SET NULL"), nullable=True)
    subject_name = Column(String(255), default="")
    topic = Column(String(255), default="")
    date = Column(String(10), default="")
    start_time = Column(String(10), default="")
    duration_minutes = Column(Integer, default=30)
    priority = Column(Integer, default=1)
    status = Column(String(20), default="pending")  # pending|completed|skipped|rescheduled
    task_type = Column(String(30), default="study")  # study|revision|practice|quiz
    completed_at = Column(DateTime, nullable=True)

    plan = relationship("StudyPlan", back_populates="tasks")
    user = relationship("User", back_populates="study_tasks")
    subject = relationship("Subject")


class StudySession(Base):
    __tablename__ = "study_sessions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    subject_id = Column(Integer, ForeignKey("subjects.id", ondelete="SET NULL"), nullable=True)
    subject_name = Column(String(255), default="")
    topic = Column(String(255), default="")
    mode = Column(String(20), default="pomodoro")
    start_time = Column(DateTime, default=now)
    end_time = Column(DateTime, nullable=True)
    duration_minutes = Column(Integer, default=0)
    completed = Column(Boolean, default=False)

    user = relationship("User", back_populates="study_sessions")
    subject = relationship("Subject")
