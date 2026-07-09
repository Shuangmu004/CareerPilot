import os
from pathlib import Path

from backend.app.ai_engine import _env, _load_dotenv
from backend.app.postgres_relational_store import PostgresRelationalStore


def initialize_database(database_url: str) -> None:
    store = PostgresRelationalStore(database_url)
    store.initialize()


def main() -> None:
    dotenv = _load_dotenv(Path(".env"))
    database_url = _env("DATABASE_URL", dotenv) or os.getenv("TEST_DATABASE_URL")
    if not database_url:
        raise SystemExit("DATABASE_URL 未配置")
    initialize_database(database_url)
    print("Postgres relational 表结构已初始化")


if __name__ == "__main__":
    main()
