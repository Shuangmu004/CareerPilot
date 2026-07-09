import argparse
import os
from pathlib import Path
from typing import Dict

from backend.app.ai_engine import _env, _load_dotenv
from backend.app.postgres_relational_store import PostgresRelationalStore
from backend.app.store import BaseStore, JsonStore


def import_json_to_store(json_path: Path, target_store: BaseStore) -> Dict[str, int]:
    source = JsonStore(json_path)
    state = source.load()
    state.ai_tasks = []
    target_store.save(state)
    counts = {
        collection: len(getattr(state, collection))
        for collection, value in state.model_fields.items()
        if isinstance(getattr(state, collection), list)
    }
    return {"total": sum(counts.values()), **counts}


def import_json_to_postgres(json_path: Path, database_url: str) -> Dict[str, int]:
    store = PostgresRelationalStore(database_url)
    store.initialize()
    return import_json_to_store(json_path, store)


def main() -> None:
    parser = argparse.ArgumentParser(description="导入用户确认保留的 CareerPilot JSON 数据到 Postgres")
    parser.add_argument(
        "--json",
        required=True,
        help="源 JSON 文件路径；仅导入已确认是真实用户数据的文件，不要把仓库空 state 当作生产种子数据",
    )
    args = parser.parse_args()

    dotenv = _load_dotenv(Path(".env"))
    database_url = _env("DATABASE_URL", dotenv) or os.getenv("TEST_DATABASE_URL")
    if not database_url:
        raise SystemExit("DATABASE_URL 未配置")

    result = import_json_to_postgres(Path(args.json), database_url)
    print(f"导入完成：{result['total']} 条记录")


if __name__ == "__main__":
    main()
