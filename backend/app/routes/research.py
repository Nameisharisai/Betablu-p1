from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from services.database import get_db
from models.research import Research
import requests
from config.settings import settings

router = APIRouter(prefix="/research", tags=["research"])

class ResearchRequest(BaseModel):
    query: str
    user_id: int

@router.post("/")
async def perform_research(request: ResearchRequest, db: Session = Depends(get_db)):
    try:
        response = requests.get(
            f"https://api.perplexity.ai/v1/search?q={request.query}",
            headers={"Authorization": f"Bearer {settings.PERPLEXITY_API_KEY}"}
        ).json()
        results = response.get("results", ["No results found"])
        db_research = Research(user_id=request.user_id, query=request.query, results=str(results))
        db.add(db_research)
        db.commit()
        return {"results": results}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))