import asyncio
import json
import logging
import os
from aiokafka import AIOKafkaProducer
from sqlalchemy import select
from app.database import async_session_factory
from app.models import Outbox  # Убедитесь, что модель Outbox описана в models.py

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("OutboxPoller")

KAFKA_BOOTSTRAP_SERVERS = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")

async def poll_outbox():
    # Инициализация Kafka Producer
    producer = AIOKafkaProducer(bootstrap_servers=KAFKA_BOOTSTRAP_SERVERS)
    await producer.start()
    logger.info("Outbox poller started and connected to Kafka.")

    try:
        while True:
            async with async_session_factory() as session:
                async with session.begin():
                    # Выбираем пачку неопубликованных событий с блокировкой строки (защита от гонок)
                    stmt = (
                        select(Outbox)
                        .where(Outbox.published == False)
                        .order_by(Outbox.created_at.asc())
                        .limit(10)
                        .with_for_update(skip_locked=True)
                    )
                    result = await session.execute(stmt)
                    outbox_events = result.scalars().all()

                    if not outbox_events:
                        await asyncio.sleep(1)
                        continue

                    for event in outbox_events:
                        try:
                            payload = (
                                json.dumps(event.payload)
                                if isinstance(event.payload, dict)
                                else event.payload
                            )
                            
                            # Отправляем сообщение в нужный топик Kafka
                            await producer.send_and_wait(
                                topic=event.topic,
                                value=payload.encode("utf-8") if isinstance(payload, str) else payload
                            )
                            
                            # Помечаем событие как опубликованное
                            event.published = True
                            logger.info(f"Event ID {event.id} (topic: {event.topic}) successfully published to Kafka.")
                        except Exception as e:
                            logger.error(f"Failed to publish event ID {event.id}: {e}")
                            raise e

    except asyncio.CancelledError:
        logger.info("Outbox poller is shutting down...")
    finally:
        await producer.stop()
        logger.info("Outbox poller stopped.")

if __name__ == "__main__":
    try:
        asyncio.run(poll_outbox())
    except KeyboardInterrupt:
        logger.info("Worker stopped by user.")