from sqlalchemy import Column, Integer, String, DateTime, Boolean
from sqlalchemy.sql import func
from .base import Base

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True)
    hashed_password = Column(String)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    chat_count_today = Column(Integer, default=0)  # Tracks daily chat usage
    coding_count_today = Column(Integer, default=0)  # Tracks daily coding usage
    is_premium = Column(Boolean, default=False)  # Tracks premium status