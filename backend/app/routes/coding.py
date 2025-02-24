from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from services.database import get_db, reset_daily_limits
from models.code import Code
from models.user import User
from services.ai import AI

router = APIRouter(prefix="/coding", tags=["coding"])
ai = AI()

class CodeRequest(BaseModel):
    code: str
    user_id: int

@router.post("/")
async def run_code(request: CodeRequest, db: Session = Depends(get_db)):
    reset_daily_limits(db, request.user_id)
    user = db.query(User).filter(User.id == request.user_id).first()
    if not user.is_premium and user.coding_count_today >= 5:
        raise HTTPException(status_code=403, detail="Coding limit exceeded (5/day for free users). Please subscribe to premium for unlimited access.")
    try:
        response = ai.generate_response(f"Execute and explain this code: {request.code}")
        db_code = Code(user_id=request.user_id, content=request.code, output=response)
        db.add(db_code)
        db.commit()
        user.coding_count_today += 1
        db.commit()
        return {"output": response}
    except Exception as e:
        db_code = Code(user_id=request.user_id, content=request.code, error=str(e))
        db.add(db_code)
        db.commit()
        raise HTTPException(status_code=400, detail=str(e))