from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from services.database import get_db
from models.subscription import Subscription
from models.user import User
from services.payments import Payments

router = APIRouter(prefix="/subscribe", tags=["subscribe"])
payments = Payments()

class SubscribeRequest(BaseModel):
    payment_method_id: str
    user_id: int

@router.post("/")
async def create_subscription(request: SubscribeRequest, db: Session = Depends(get_db)):
    try:
        user = db.query(User).filter(User.id == request.user_id).first()
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        customer = payments.create_customer(email=user.email)
        subscription = payments.create_subscription(customer.id, "price_123")  # Replace with actual price ID
        db_subscription = Subscription(user_id=request.user_id, stripe_customer_id=customer.id, stripe_subscription_id=subscription.id, is_active=True)
        db.add(db_subscription)
        user.is_premium = True  # Update premium status
        db.commit()
        return {"message": "Subscription created successfully"}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))