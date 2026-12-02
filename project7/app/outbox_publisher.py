import asyncio
import json
import logging
import os
from aiokafka import AIOKafkaProducer
from sqlalchemy import text

from app.database import async_session_factory

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class OutboxPublisher:
    """Читает outbox-таблицу и публикует события в Kafka."""

    def __init__(self, bootstrap_servers: str, poll_interval: float = 0.1):
        self.bootstrap_servers = bootstrap_servers
        self.poll_interval = poll_interval
        self.producer: AIOKafkaProducer | None = None

    async def start(self):
        self.producer = AIOKafkaProducer(
            bootstrap_servers=self.bootstrap_servers,
            acks="all",
            enable_idempotence=True,
        )
        await self.producer.start()
        logger.info("Outbox publisher started")

    async def stop(self):
        if self.producer:
            await self.producer.stop()

    async def run(self):
        """Главный цикл."""
        while True:
            try:
                await self._publish_batch()
            except Exception as e:
                logger.error(f"Outbox publish error: {e}")
            await asyncio.sleep(self.poll_interval)

    async def _publish_batch(self):
        async with async_session_factory() as db:
            async with db.begin():
                result = await db.execute(
                    text(
                        """
                        SELECT id, aggregate_type, aggregate_id, event_type, payload
                        FROM outbox
                        WHERE published = FALSE
                        ORDER BY id
                        LIMIT 100
                        FOR UPDATE SKIP LOCKED
                        """
                    )
                )
                rows = result.mappings().all()

                if not rows:
                    return

                for row in rows:
                    payload_dict = (
                        row["payload"]
                        if isinstance(row["payload"], dict)
                        else json.loads(row["payload"])
                    )
                    topic = payload_dict.get("topic") or row["event_type"]
                    key_str = payload_dict.get("partition_key") or row["aggregate_id"]

                    key = key_str.encode() if key_str else None
                    value = json.dumps(payload_dict).encode()

                    await self.producer.send_and_wait(
                        topic,
                        value=value,
                        key=key,
                    )

                    await db.execute(
                        text(
                            """
                            UPDATE outbox
                            SET published = TRUE, published_at = NOW()
                            WHERE id = :id
                            """
                        ),
                        {"id": row["id"]},
                    )

                logger.info(f"Published {len(rows)} events")


async def main():
    bootstrap = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "kafka:9092")
    publisher = OutboxPublisher(bootstrap_servers=bootstrap)
    await publisher.start()
    try:
        await publisher.run()
    finally:
        await publisher.stop()


if __name__ == "__main__":
    asyncio.run(main())