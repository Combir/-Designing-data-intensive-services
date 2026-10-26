import subprocess
import asyncio
import json
import logging
import os
from aiokafka import AIOKafkaConsumer

KAFKA_CONTAINER = "kafka"

result = subprocess.run(
    ["docker", "compose", "exec", "-T", KAFKA_CONTAINER,
     "kafka-consumer-groups", "--bootstrap-server", "localhost:9092",
     "--describe", "--group", "order-analytics"],
    capture_output=True, text=True
)

print("=" * 80)
print("CONSUMER LAG: order-analytics")
print("=" * 80)

if result.returncode == 0 and result.stdout.strip():
    print(result.stdout)
    
    # Парсим lag из таблицы
    lines = result.stdout.strip().split("\n")
    total_lag = 0
    for line in lines[1:]:  # Пропускаем заголовок
        parts = line.split()
        if len(parts) >= 7:
            try:
                lag = int(parts[-1])
                total_lag += lag
            except ValueError:
                pass
    
    print(f"\nСуммарный lag: {total_lag}")
    if total_lag == 0:
        print("✓ Consumer успевает за producer'ом")
    elif total_lag < 100:
        print("⚠️  Небольшой lag — consumer почти успевает")
    else:
        print("✗ Большой lag — нужен ещё consumer или оптимизация")
else:
    print("Group order-analytics не найдена или Kafka недоступна")
    print(result.stderr[:300])