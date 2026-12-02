import asyncio
import grpc
from grpc import aio
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError

from app.database import async_session_factory
from app.generated import catalog_pb2, catalog_pb2_grpc
from app.models import Product


class CatalogServicer(catalog_pb2_grpc.CatalogServiceServicer):
    """gRPC-реализация сервиса каталога."""

    async def GetProduct(self, request, context):
        async with async_session_factory() as db:
            product = await db.get(Product, request.id)
            if not product:
                await context.abort(grpc.StatusCode.NOT_FOUND, "Product not found")
            return catalog_pb2.Product(
                id=product.id,
                sku=product.sku,
                name=product.name,
                price=str(product.price),
                stock=product.stock,
            )

    async def ListProducts(self, request, context):
        async with async_session_factory() as db:
            result = await db.execute(
                select(Product).limit(request.limit).offset(request.offset)
            )
            products = result.scalars().all()
            return catalog_pb2.ListProductsResponse(
                products=[
                    catalog_pb2.Product(
                        id=p.id,
                        sku=p.sku,
                        name=p.name,
                        price=str(p.price),
                        stock=p.stock,
                    )
                    for p in products
                ],
                total=len(products),
            )

    async def ReserveStock(self, request, context):
        """Идемпотентно резервирует stock под заказ по order_id."""
        async with async_session_factory() as db:
            async with db.begin():
                existing = await db.execute(
                    text(
                        """
                        SELECT order_id, status, quantity
                        FROM stock_reservations
                        WHERE order_id = :order_id
                        """
                    ),
                    {"order_id": request.order_id},
                )
                row = existing.mappings().first()
                if row is not None:
                    return catalog_pb2.ReserveStockResponse(
                        success=True,
                        message=f"Reserved {row['quantity']}",
                    )

                product = await db.scalar(
                    select(Product)
                    .where(Product.id == request.product_id)
                    .with_for_update()
                )
                if not product:
                    return catalog_pb2.ReserveStockResponse(
                        success=False, message="Product not found"
                    )
                if product.stock < request.quantity:
                    return catalog_pb2.ReserveStockResponse(
                        success=False, message="Insufficient stock"
                    )

                product.stock -= request.quantity
                try:
                    await db.execute(
                        text(
                            """
                            INSERT INTO stock_reservations (order_id, product_id, quantity, status)
                            VALUES (:order_id, :product_id, :quantity, 'reserved')
                            """
                        ),
                        {
                            "order_id": request.order_id,
                            "product_id": request.product_id,
                            "quantity": request.quantity,
                        },
                    )
                except IntegrityError:
                    await db.rollback()
                    return catalog_pb2.ReserveStockResponse(
                        success=True,
                        message=f"Reserved {request.quantity}",
                    )

                return catalog_pb2.ReserveStockResponse(
                    success=True, message=f"Reserved {request.quantity}"
                )

    async def ReleaseStock(self, request, context):
        """Идемпотентно возвращает stock по order_id."""
        async with async_session_factory() as db:
            async with db.begin():
                res = await db.execute(
                    text(
                        """
                        SELECT order_id, product_id, quantity, status
                        FROM stock_reservations
                        WHERE order_id = :order_id
                        FOR UPDATE
                        """
                    ),
                    {"order_id": request.order_id},
                )
                row = res.mappings().first()
                if row is None or row["status"] == "released":
                    return catalog_pb2.ReleaseStockResponse(success=True)

                product = await db.scalar(
                    select(Product)
                    .where(Product.id == row["product_id"])
                    .with_for_update()
                )
                if product:
                    product.stock += row["quantity"]

                await db.execute(
                    text(
                        """
                        UPDATE stock_reservations
                        SET status = 'released', updated_at = NOW()
                        WHERE order_id = :order_id
                        """
                    ),
                    {"order_id": request.order_id},
                )
                return catalog_pb2.ReleaseStockResponse(success=True)


async def serve():
    server = aio.server()
    catalog_pb2_grpc.add_CatalogServiceServicer_to_server(
        CatalogServicer(), server
    )
    server.add_insecure_port("[::]:50051")
    await server.start()
    print("gRPC catalog service listening on :50051")
    await server.wait_for_termination()


if __name__ == "__main__":
    asyncio.run(serve())