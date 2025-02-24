from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.ext.declarative import declarative_base
from config.settings import settings
from datetime import datetime, date

engine = create_engine(settings.DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def reset_daily_limits(db, user_id: int):
    from models.user import User
    user = db.query(User).filter(User.id == user_id).first()
    if user and user.updated_at.date() < date.today():
        user.chat_count_today = 0
        user.coding_count_today = 0
        db.commit()