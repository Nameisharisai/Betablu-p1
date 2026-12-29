"""FastAPI entry point with typed requests, same-origin enforcement, and local UI."""
import os
import secrets
from pathlib import Path
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, FileResponse
from pydantic import BaseModel, ConfigDict, Field, StrictBool, StrictInt
from .agent import Agent
from .brain import make_agent
# Load LangGraph before serving requests to avoid a slow first invocation.
from .graph import make_graph  # noqa: F401

class RunRequest(BaseModel):
    model_config=ConfigDict(extra="forbid")
    request: str=Field(min_length=1,max_length=4000)
class DecisionRequest(BaseModel):
    model_config=ConfigDict(extra="forbid")
    run_id: str=Field(pattern=r"^[a-f0-9]{24}$")
    position: StrictInt=Field(ge=1,le=8)
    token: str=Field(min_length=1,max_length=120)
    approve: StrictBool

STATIC=Path(__file__).with_name("static")
def create_app(agent=None, port=8765):
    # Single-user local only. Do not expose via a public proxy.
    agent=agent or make_agent(os.getenv("BETABLU_DB","data/workspace.db"))
    token=secrets.token_urlsafe(32)
    host=f"127.0.0.1:{port}"
    app=FastAPI(title="BetaBlu Agent API",version="0.2.0",docs_url=None,redoc_url=None,openapi_url="/api/openapi.json")
    @app.middleware("http")
    async def guard(req:Request,call_next):
        headers={"Cache-Control":"no-store","X-Content-Type-Options":"nosniff","X-Frame-Options":"DENY",
                 "Referrer-Policy":"no-referrer","Content-Security-Policy":"default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"}
        error=None;status=403
        if req.headers.get("host")!=host: error="Invalid host"
        elif req.headers.get("origin") not in (None,"http://"+host): error="Cross-origin requests are blocked"
        elif req.headers.get("sec-fetch-site")=="cross-site":error="Cross-site requests are blocked"
        elif req.method=="POST":
            if not secrets.compare_digest(req.headers.get("x-betablu-csrf",""),token):error="Missing or invalid workspace token"
            elif req.headers.get("content-type","").split(";")[0].strip()!="application/json":error="JSON required";status=415
            else:
                try:length=int(req.headers.get("content-length","0"))
                except ValueError:length=0
                if not 1<=length<=65536:error="Request size out of range";status=413
        if error: return JSONResponse({"error":error},status_code=status,headers=headers)
        try: response=await call_next(req)
        except ValueError as exc:response=JSONResponse({"error":str(exc)},status_code=400)
        except Exception:response=JSONResponse({"error":"Workspace error; no success is claimed"},status_code=500)
        for k,v in headers.items(): response.headers[k]=v
        return response
    @app.get("/",include_in_schema=False)
    def index():return FileResponse(STATIC/"index.html",media_type="text/html")
    @app.get("/app.js",include_in_schema=False)
    def js():return FileResponse(STATIC/"app.js",media_type="application/javascript")
    @app.get("/style.css",include_in_schema=False)
    def css():return FileResponse(STATIC/"style.css",media_type="text/css")
    @app.get("/api/session")
    def session():return {"token":token,"mode":agent.mode,"engine":"langgraph","api":"fastapi"}
    @app.get("/api/state")
    def state():return {**agent.snapshot(),"engine":"langgraph","api":"fastapi"}
    @app.get("/api/runs/{rid}")
    def run(rid:str):return agent.get_run(rid)
    @app.post("/api/runs",status_code=201)
    def start(body:RunRequest):return agent.start(body.request)
    @app.post("/api/decision")
    def decision(body:DecisionRequest):return agent.decide(body.run_id,body.position,body.token,body.approve)
    return app

def main():
    import argparse, uvicorn
    p=argparse.ArgumentParser(description="BetaBlu FastAPI/LangGraph workspace")
    p.add_argument("--port",type=int,default=8765)
    p.add_argument("--db",default=os.getenv("BETABLU_DB","data/workspace.db"))
    args=p.parse_args()
    uvicorn.run(create_app(make_agent(args.db),args.port),host="127.0.0.1",port=args.port,access_log=False)
