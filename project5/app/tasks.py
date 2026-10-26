from celery import Celery
from celery.schedules import crontab

celery_app = Celery(
    "shop",
    broker="redis://localhost:6379/1",
    backend="redis://localhost:6379/2",
)

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="UTC",
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    task_default_retry_delay=10,
    task_max_retries=3,
)


@celery_app.task(bind=True, max_retries=3)
def send_email(self, to: str, subject: str, body: str):
    try:
        # Реальная отправка email
        print(f"Sending email to {to}: {subject}")
    except Exception as exc:
        raise self.retry(exc=exc, countdown=60)


@celery_app.task
def update_analytics(order_id: int, total: float):
    print(f"Analytics: order {order_id} with total {total}")