from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from services.database import get_db
from models.agent import Agent
from services.ai import AI

router = APIRouter(prefix="/agents", tags=["agents"])
ai = AI()

class AgentCreate(BaseModel):
    name: str
    user_id: int
    prompt: str
    model: str = "openai"  # Default to OpenAI, can be "claude", "gemini", or "mistral"
    tools: list = ["SearchResearch", "SendSlackNotification", "CreateNotionPage"]  # Default tools

class AgentRun(BaseModel):
    input: str

@router.get("/")
async def list_agents(user_id: int, db: Session = Depends(get_db)):
    agents = db.query(Agent).filter(Agent.user_id == user_id).all()
    return [{"id": a.id, "name": a.name, "config": eval(a.config)} for a in agents]

@router.post("/")
async def create_agent(agent: AgentCreate, db: Session = Depends(get_db)):
    tools = ai.get_tools(agent.user_id)
    selected_tools = [t for t in tools if t.name in agent.tools]
    agent_chain = ai.create_agent_chain(selected_tools, agent.prompt, model=agent.model)
    config = {
        "prompt": agent.prompt,
        "model": agent.model,
        "tools": [t.name for t in selected_tools],
        "chain": str(agent_chain)  # Serialize for storage
    }
    db_agent = Agent(user_id=agent.user_id, name=agent.name, config=str(config))
    db.add(db_agent)
    db.commit()
    db.refresh(db_agent)
    return {"agent": {"id": db_agent.id, "name": db_agent.name, "config": config}}

@router.post("/{agent_id}/run")
async def run_agent(agent_id: int, input_data: AgentRun, db: Session = Depends(get_db)):
    agent = db.query(Agent).filter(Agent.id == agent_id).first()
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    config = eval(agent.config)  # Deserialize
    tools = ai.get_tools(config.get("user_id", 0))  # Assume user_id is stored or passed
    selected_tools = [t for t in tools if t.name in config["tools"]]
    agent_chain = ai.create_agent_chain(selected_tools, config["prompt"], model=config["model"])
    response = agent_chain.run(input_data.input)
    return {"response": response}