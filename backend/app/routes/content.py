from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from services.database import get_db
from models.research import Research
from services.ai import AI

router = APIRouter(prefix="/content", tags=["content"])
ai = AI()

class ContentRequest(BaseModel):
    prompt: str
    user_id: int

@router.post("/")
async def generate_content(request: ContentRequest, db: Session = Depends(get_db)):
    try:
        response = ai.generate_response(f"Generate content for: {request.prompt}")
        db_content = Research(user_id=request.user_id, query=request.prompt, results=response)  # Reuse Research model
        db.add(db_content)
        db.commit()
        return {"content": response}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))