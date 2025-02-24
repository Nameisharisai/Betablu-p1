from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from services.database import get_db, reset_daily_limits
from models.message import Message
from models.user import User
from services.ai import AI
from datetime import date

router = APIRouter(prefix="/chat", tags=["chat"])
ai = AI()

@router.get("/")
async def get_chat_history(user_id: int, db: Session = Depends(get_db)):
    reset_daily_limits(db, user_id)
    user = db.query(User).filter(User.id == user_id).first()
    if not user.is_premium and user.chat_count_today >= 10:
        raise HTTPException(status_code=403, detail="Chat limit exceeded (10/day for free users). Please subscribe to premium for unlimited access.")
    messages = db.query(Message).filter(Message.user_id == user_id).order_by(Message.created_at.asc()).all()
    return [{"id": m.id, "content": m.content, "is_user": m.is_user, "created_at": m.created_at.isoformat()} for m in messages]

@router.post("/")
async def send_message(user_id: int, content: str, db: Session = Depends(get_db)):
    reset_daily_limits(db, user_id)
    user = db.query(User).filter(User.id == user_id).first()
    if not user.is_premium and user.chat_count_today >= 10:
        raise HTTPException(status_code=403, detail="Chat limit exceeded (10/day for free users). Please subscribe to premium for unlimited access.")
    db_message = Message(user_id=user_id, content=content, is_user=True)
    db.add(db_message)
    db.commit()
    user.chat_count_today += 1
    db.commit()
    response = ai.generate_response(content)
    db_response = Message(user_id=user_id, content=response, is_user=False)
    db.add(db_response)
    db.commit()
    return {"message": response}