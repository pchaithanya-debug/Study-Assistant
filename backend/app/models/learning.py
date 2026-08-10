from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text, Boolean, Float, JSON
from sqlalchemy.orm import relationship
from .user import now
from ..core.database import Base


class Flashcard(Base):
    __tablename__ = "flashcards"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    subject_id = Column(Integer, ForeignKey("subjects.id", ondelete="SET NULL"), nullable=True)
    topic_id = Column(Integer, ForeignKey("topics.id", ondelete="SET NULL"), nullable=True)
    question = Column(Text, nullable=False)
    answer = Column(Text, nullable=False)
    source = Column(String(30), default="manual")  # ai | document | quiz | manual
    difficulty = Column(String(20), default="Medium")

    # spaced repetition
    ease = Column(Float, default=2.5)
    interval_days = Column(Integer, default=0)
    review_count = Column(Integer, default=0)
    last_reviewed_at = Column(DateTime, nullable=True)
    next_review_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=now)

    user = relationship("User", back_populates="flashcards")
    subject = relationship("Subject")
    topic = relationship("Topic")
    reviews = relationship("FlashcardReview", back_populates="flashcard", cascade="all, delete-orphan")


class FlashcardReview(Base):
    __tablename__ = "flashcard_reviews"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    flashcard_id = Column(Integer, ForeignKey("flashcards.id", ondelete="CASCADE"), index=True, nullable=False)
    rating = Column(String(20), nullable=False)  # again|hard|good|easy
    reviewed_at = Column(DateTime, default=now)

    flashcard = relationship("Flashcard", back_populates="reviews")


class Achievement(Base):
    __tablename__ = "achievements"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(80), unique=True, index=True, nullable=False)
    title = Column(String(160), nullable=False)
    description = Column(Text, default="")
    icon = Column(String(40), default="trophy")
    xp_reward = Column(Integer, default=0)


class UserAchievement(Base):
    __tablename__ = "user_achievements"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    achievement_id = Column(Integer, ForeignKey("achievements.id", ondelete="CASCADE"), index=True, nullable=False)
    unlocked_at = Column(DateTime, default=now)

    user = relationship("User", back_populates="achievements")
    achievement = relationship("Achievement")


class DailyChallenge(Base):
    __tablename__ = "daily_challenges"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    date = Column(String(10), index=True, nullable=False)
    subject = Column(String(255), default="")
    topic = Column(String(255), default="")
    title = Column(String(255), default="Daily Challenge")
    question_count = Column(Integer, default=5)
    duration_minutes = Column(Integer, default=10)
    xp_reward = Column(Integer, default=50)
    status = Column(String(20), default="pending")  # pending|completed|expired
    completed_at = Column(DateTime, nullable=True)

    user = relationship("User", back_populates="daily_challenges")


class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    title = Column(String(255), nullable=False)
    message = Column(Text, default="")
    type = Column(String(40), default="info")
    is_read = Column(Boolean, default=False)
    link = Column(String(255), default="")
    created_at = Column(DateTime, default=now)

    user = relationship("User", back_populates="notifications")


class CodingSession(Base):
    __tablename__ = "coding_sessions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    language = Column(String(40), default="python")
    code = Column(Text, default="")
    problem = Column(Text, default="")
    analysis = Column(Text, default="")
    created_at = Column(DateTime, default=now)

    user = relationship("User", back_populates="coding_sessions")


class Recommendation(Base):
    __tablename__ = "recommendations"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    title = Column(String(255), nullable=False)
    message = Column(Text, default="")
    category = Column(String(50), default="general")  # weak_topic|quiz|flashcard|task|revision|exam|streak
    priority = Column(Integer, default=1)
    link = Column(String(255), default="")
    is_actioned = Column(Boolean, default=False)
    created_at = Column(DateTime, default=now)

    user = relationship("User", back_populates="recommendations")
