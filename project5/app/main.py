import uuid
import time
from fastapi import FastAPI, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import Order, Outbox
from app.tasks import send_email

app = FastAPI()

@app.post("/orders", status_code=201)
async def create_order(
    order_data: dict,
    db: AsyncSession = Depends(get_db),
):
    # 1. Создаём заказ
    order = Order(
        user_id=order_data["user_id"],
        status="pending",
        total=sum(item["price"] * item["qty"] for item in order_data["items"]),
    )
    db.add(order)
    await db.flush()
    
    # 2. Пишем в outbox (в той же транзакции!)
    event = {
        "event_id": str(uuid.uuid4()),
        "order_id": order.id,
        "user_id": order.user_id,
        "total": float(order.total),
        "timestamp": time.time(),
    }
    db.add(Outbox(topic="order.created", payload=event, published=False))
    
    await db.commit()
    
    # 3. Отправляем email асинхронно через Celery
    send_email.delay(
        to=order_data["email"],
        subject=f"Заказ #{order.id} создан",
        body=f"Сумма: {order.total} руб.",
    )
    
    return {"order_id": order.id, "status": "created"}