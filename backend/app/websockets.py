from fastapi import WebSocket, WebSocketDisconnect
from services.ai import AI
from services.database import get_db, reset_daily_limits
from models.user import User

ai = AI()

async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    try:
        while True:
            data = await websocket.receive_text()
            user_id = int(data.get("user_id", 0))  # Assume user_id is in data
            db = next(get_db())
            reset_daily_limits(db, user_id)
            user = db.query(User).filter(User.id == user_id).first()
            if not user.is_premium and user.chat_count_today >= 10:
                await websocket.send_text({"error": "Chat limit exceeded (10/day for free users). Please subscribe to premium for unlimited access."})
                continue
            response = ai.generate_response(data["message"])
            user.chat_count_today += 1
            db.commit()
            await websocket.send_text({"message": response})
    except WebSocketDisconnect:
        await websocket.close()
    except Exception as e:
        await websocket.send_text({"error": str(e)})
        await websocket.close()