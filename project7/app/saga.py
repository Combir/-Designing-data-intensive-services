from dataclasses import dataclass, field
from enum import Enum
from typing import Callable, Optional
import logging
import uuid

logger = logging.getLogger(__name__)


class SagaStatus(Enum):
    PENDING = "pending"
    COMPLETED = "completed"
    COMPENSATING = "compensating"
    FAILED = "failed"


@dataclass
class SagaStep:
    name: str
    action: Callable
    compensation: Callable


@dataclass
class SagaResult:
    saga_id: str
    status: SagaStatus
    completed_steps: list[str]
    compensated_steps: list[str]
    error: Optional[str] = None


class OrderSaga:
    """Saga для оформления заказа."""

    def __init__(self, steps: list[SagaStep]):
        self.steps = steps
        self.saga_id = str(uuid.uuid4())

    async def execute(self, context: dict) -> SagaResult:
        completed = []
        
        for step in self.steps:
            try:
                logger.info(f"[Saga {self.saga_id}] Executing step: {step.name}")
                await step.action(context)
                completed.append(step)
                logger.info(f"[Saga {self.saga_id}] Step {step.name} completed")
            except Exception as e:
                logger.error(f"[Saga {self.saga_id}] Step {step.name} failed: {e}")
                compensated = await self._compensate(completed, context)
                return SagaResult(
                    saga_id=self.saga_id,
                    status=SagaStatus.FAILED,
                    completed_steps=[s.name for s in completed],
                    compensated_steps=compensated,
                    error=str(e),
                )
        
        return SagaResult(
            saga_id=self.saga_id,
            status=SagaStatus.COMPLETED,
            completed_steps=[s.name for s in completed],
            compensated_steps=[],
        )

    async def _compensate(self, completed: list[SagaStep], context: dict) -> list[str]:
        compensated = []
        for step in reversed(completed):
            try:
                logger.warning(f"[Saga {self.saga_id}] Compensating: {step.name}")
                await step.compensation(context)
                compensated.append(step.name)
            except Exception as e:
                logger.critical(
                    f"[Saga {self.saga_id}] Compensation of {step.name} failed: {e}. "
                    f"Manual intervention required!"
                )
        return compensated

async def create_order_saga(order_data: dict, catalog_client, payment_client):
    context = {
        "order_id": str(uuid.uuid4()),
        "product_id": order_data["product_id"],
        "quantity": order_data["quantity"],
        "amount": order_data["amount"],
        "user_id": order_data["user_id"],
    }
    
    async def reserve_stock(ctx):
        result = await catalog_client.reserve_stock(
            product_id=ctx["product_id"],
            quantity=ctx["quantity"],
            order_id=ctx["order_id"],
        )
        if not result.success:
            raise Exception(f"Stock reservation failed: {result.message}")
    
    async def release_stock(ctx):
        await catalog_client.release_stock(
            product_id=ctx["product_id"],
            quantity=ctx["quantity"],
            order_id=ctx["order_id"],
        )
    
    async def charge_payment(ctx):
        result = await payment_client.charge(
            user_id=ctx["user_id"],
            amount=ctx["amount"],
            idempotency_key=ctx["order_id"],
        )
        if not result.success:
            raise Exception(f"Payment failed: {result.message}")
    
    async def refund_payment(ctx):
        await payment_client.refund(
            idempotency_key=ctx["order_id"],
        )
    
    saga = OrderSaga([
        SagaStep("reserve_stock", reserve_stock, release_stock),
        SagaStep("charge_payment", charge_payment, refund_payment),
    ])
    
    return await saga.execute(context)