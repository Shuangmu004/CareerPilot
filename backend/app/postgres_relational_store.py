from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Callable, Dict, Iterable, List, Optional, Type, TypeVar

from pydantic import BaseModel

from .postgres_store import COLLECTION_MODELS
from .schemas import ApiState


T = TypeVar("T", bound=BaseModel)


@dataclass(frozen=True)
class TableSpec:
    collection: str
    suffix: str
    model: Type[BaseModel]
    indexed_fields: tuple[str, ...] = ()


TABLE_SPECS: tuple[TableSpec, ...] = (
    TableSpec("jobs", "jobs", COLLECTION_MODELS["jobs"], ("status", "created_at", "updated_at")),
    TableSpec("analyses", "job_analyses", COLLECTION_MODELS["analyses"], ("job_id", "source", "created_at")),
    TableSpec("resumes", "resumes", COLLECTION_MODELS["resumes"], ("created_at", "updated_at")),
    TableSpec("versions", "resume_versions", COLLECTION_MODELS["versions"], ("resume_id", "target_job_id", "status", "created_at")),
    TableSpec("applications", "applications", COLLECTION_MODELS["applications"], ("job_id", "resume_version_id", "status", "created_at", "updated_at")),
    TableSpec("application_events", "application_events", COLLECTION_MODELS["application_events"], ("application_id", "event_type", "due_date", "created_at")),
    TableSpec("match_reports", "match_reports", COLLECTION_MODELS["match_reports"], ("job_id", "resume_id", "resume_version_id", "source", "provider", "model", "status", "created_at")),
    TableSpec("suggestions", "ai_suggestions", COLLECTION_MODELS["suggestions"], ("resume_version_id", "target_job_id", "ai_call_id", "status", "created_at")),
    TableSpec("strategy_reports", "strategy_reports", COLLECTION_MODELS["strategy_reports"], ("source", "provider", "model", "created_at")),
    TableSpec("job_priority_scores", "job_priority_scores", COLLECTION_MODELS["job_priority_scores"], ("job_id", "source", "provider", "model", "created_at")),
    TableSpec("interview_prep_packs", "interview_prep_packs", COLLECTION_MODELS["interview_prep_packs"], ("job_id", "resume_version_id", "source", "provider", "model", "created_at")),
    TableSpec("evidence_items", "evidence_items", COLLECTION_MODELS["evidence_items"], ("source_type", "source_id", "verification_status", "created_at", "updated_at")),
    TableSpec("evidence_candidates", "evidence_candidates", COLLECTION_MODELS["evidence_candidates"], ("source_type", "source_id", "ai_call_id", "status", "created_at", "updated_at")),
    TableSpec("evidence_usages", "evidence_usages", COLLECTION_MODELS["evidence_usages"], ("evidence_item_id", "target_type", "target_id", "purpose", "created_at")),
    TableSpec("exports", "pdf_exports", COLLECTION_MODELS["exports"], ("resume_version_id", "status", "created_at")),
    TableSpec("ai_call_records", "ai_call_records", COLLECTION_MODELS["ai_call_records"], ("purpose", "provider", "model", "status", "created_at")),
    TableSpec(
        "ai_tasks",
        "ai_tasks",
        COLLECTION_MODELS["ai_tasks"],
        (
            "task_type",
            "status",
            "idempotency_key",
            "requester_id",
            "session_id",
            "provider",
            "model",
            "created_at",
            "started_at",
            "finished_at",
            "heartbeat_at",
        ),
    ),
)


DEFAULT_PREFIX = "careerpilot"
REQUIRED_TABLES = tuple(f"{DEFAULT_PREFIX}_{spec.suffix}" for spec in TABLE_SPECS)
REQUIRED_INDEXES = tuple(
    f"idx_{DEFAULT_PREFIX}_{spec.suffix}_{field}"
    for spec in TABLE_SPECS
    for field in spec.indexed_fields
)


def _safe_identifier(value: str) -> str:
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", value):
        raise ValueError(f"Unsafe SQL identifier: {value!r}")
    return value


def _column_type(field: str) -> str:
    if field.endswith("_at"):
        return "TIMESTAMPTZ"
    if field.endswith("_date"):
        return "DATE"
    if field in {"score", "duration_ms", "first_event_ms", "retry_count", "max_retries"}:
        return "INTEGER"
    if field in {"cache_hit", "streaming_enabled", "analysis_stale"}:
        return "BOOLEAN"
    return "TEXT"


class PostgresRelationalStore:
    def __init__(self, database_url: str, table_prefix: str = DEFAULT_PREFIX):
        self.database_url = database_url
        self.table_prefix = _safe_identifier(table_prefix)
        self.specs = TABLE_SPECS
        self._spec_by_collection = {spec.collection: spec for spec in self.specs}

    def _table_name(self, spec: TableSpec) -> str:
        return _safe_identifier(f"{self.table_prefix}_{spec.suffix}")

    def _connect(self):
        import psycopg

        try:
            return psycopg.connect(self.database_url)
        except psycopg.Error as exc:
            raise RuntimeError(f"Postgres 连接失败，已隐藏连接凭证：{exc.__class__.__name__}") from None

    def initialize(self) -> None:
        with self._connect() as connection:
            for spec in self.specs:
                table = self._table_name(spec)
                declared_fields = [field for field in spec.indexed_fields if field not in {"created_at", "updated_at"}]
                indexed_columns = ",\n          ".join(
                    f"{_safe_identifier(field)} {_column_type(field)}" for field in declared_fields
                )
                extra_columns = f",\n          {indexed_columns}" if indexed_columns else ""
                connection.execute(
                    f"""
                    CREATE TABLE IF NOT EXISTS {table} (
                      id TEXT PRIMARY KEY,
                      payload JSONB NOT NULL,
                      created_at TIMESTAMPTZ DEFAULT now(),
                      updated_at TIMESTAMPTZ DEFAULT now()
                      {extra_columns}
                    )
                    """
                )
                for field in spec.indexed_fields:
                    index_name = _safe_identifier(f"idx_{table}_{field}")
                    connection.execute(
                        f"CREATE INDEX IF NOT EXISTS {index_name} ON {table} ({_safe_identifier(field)})"
                    )

    def clear(self) -> None:
        with self._connect() as connection:
            for spec in self.specs:
                connection.execute(f"DELETE FROM {self._table_name(spec)}")

    def load(self) -> ApiState:
        state = ApiState()
        with self._connect() as connection:
            for spec in self.specs:
                rows = connection.execute(f"SELECT payload FROM {self._table_name(spec)} ORDER BY created_at").fetchall()
                setattr(state, spec.collection, [spec.model.model_validate(row[0]) for row in rows])
        return state

    def save(self, state: ApiState) -> ApiState:
        with self._connect() as connection:
            for spec in self.specs:
                connection.execute(f"DELETE FROM {self._table_name(spec)}")
                for item in getattr(state, spec.collection):
                    self._upsert_with_connection(connection, spec, item)
        return state

    def list_items(self, collection: str) -> List[BaseModel]:
        return list(getattr(self.load(), collection))

    def get_item(self, collection: str, item_id: str) -> Optional[BaseModel]:
        spec = self._spec_by_collection[collection]
        with self._connect() as connection:
            row = connection.execute(
                f"SELECT payload FROM {self._table_name(spec)} WHERE id = %s",
                (item_id,),
            ).fetchone()
        return spec.model.model_validate(row[0]) if row else None

    def upsert_item(self, collection: str, item: T) -> T:
        spec = self._spec_by_collection[collection]
        with self._connect() as connection:
            self._upsert_with_connection(connection, spec, item)
        return item

    def delete_item(self, collection: str, item_id: str) -> bool:
        spec = self._spec_by_collection[collection]
        with self._connect() as connection:
            result = connection.execute(f"DELETE FROM {self._table_name(spec)} WHERE id = %s", (item_id,))
            return result.rowcount > 0

    def update_item(self, collection: str, item_id: str, updater: Callable[[T], T]) -> Optional[T]:
        current = self.get_item(collection, item_id)
        if not current:
            return None
        updated = updater(current)
        self.upsert_item(collection, updated)
        return updated

    def table_counts(self) -> Dict[str, int]:
        counts: Dict[str, int] = {}
        with self._connect() as connection:
            for spec in self.specs:
                counts[self._table_name(spec)] = connection.execute(
                    f"SELECT count(*) FROM {self._table_name(spec)}"
                ).fetchone()[0]
        return counts

    def _upsert_with_connection(self, connection, spec: TableSpec, item: BaseModel) -> None:
        from psycopg.types.json import Jsonb

        payload = item.model_dump(mode="json")
        table = self._table_name(spec)
        columns = ["id", "payload", *spec.indexed_fields]
        values = [item.id, Jsonb(payload), *[payload.get(field) for field in spec.indexed_fields]]
        placeholders = ", ".join(["%s"] * len(columns))
        column_sql = ", ".join(_safe_identifier(column) for column in columns)
        update_fields = [field for field in spec.indexed_fields if field not in {"created_at", "updated_at"}]
        update_sql = ", ".join(
            [f"payload = EXCLUDED.payload", "updated_at = now()"]
            + [f"{_safe_identifier(field)} = EXCLUDED.{_safe_identifier(field)}" for field in update_fields]
        )
        connection.execute(
            f"""
            INSERT INTO {table} ({column_sql})
            VALUES ({placeholders})
            ON CONFLICT (id)
            DO UPDATE SET {update_sql}
            """,
            tuple(values),
        )
