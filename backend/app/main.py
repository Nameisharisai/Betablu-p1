from fastapi import FastAPI
from routes import auth_router, chat_router, coding_router, research_router, agents_router, content_router, subscribe_router
from websocket import websocket_endpoint
from services.database import Base, engine

app = FastAPI()

# Create database tables
Base.metadata.create_all(bind=engine)

# Include routers
app.include_router(auth_router)
app.include_router(chat_router, prefix="/api/v1")
app.include_router(coding_router, prefix="/api/v1")
app.include_router(research_router, prefix="/api/v1")
app.include_router(agents_router, prefix="/api/v1")
app.include_router(content_router, prefix="/api/v1")
app.include_router(subscribe_router, prefix="/api/v1")

@app.websocket("/ws/chat")
async def websocket_chat(websocket: WebSocket):
    await websocket_endpoint(websocket)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)