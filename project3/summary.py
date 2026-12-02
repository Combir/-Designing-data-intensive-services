import subprocess

CONTAINER_NAME = "project3-postgres-1"
DB_USER = "postgres"
DB_NAME = "app_db"


def run_psql(sql: str) -> str:
    try:
        result = subprocess.run(
            [
                "docker",
                "exec",
                "-i",
                CONTAINER_NAME,
                "psql",
                "-U",
                DB_USER,
                "-d",
                DB_NAME,
                "-t",
                "-A",
                "-c",
                sql,
            ],
            capture_output=True,
            text=True,
            check=True,
        )
        return result.stdout.strip()
    except subprocess.CalledProcessError as e:
        err = (e.stderr or "").strip()
        return f"Error: {err or e}"
    except Exception as e:
        return f"Error: {e}"


print("-" * 60)
print("ИТОГОВАЯ СВОДКА ПО МОДУЛЮ ИЗ КОНТЕЙНЕРА")
print("-" * 60)
print()

db_size = run_psql(f"SELECT pg_size_pretty(pg_database_size('{DB_NAME}'));")
print(f" Размер базы данных в PostgreSQL: {db_size}")

print("\n Количество строк в таблицах:")
for table in ["users", "products", "orders", "order_items"]:
    count = run_psql(f"SELECT COUNT(*) FROM {table};")
    print(f"  • {table}: {count}")

print("-" * 60)