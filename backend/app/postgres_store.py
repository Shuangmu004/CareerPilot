from typing import Callable, Dict, List, Optional, Type, TypeVar

from pydantic import BaseModel

from .schemas import (
    AiCallRecord,
    AiSuggestion,
    AiTask,
    ApiState,
    Application,
    ApplicationEvent,
    CareerStrategyReport,
    EvidenceCandidate,
    EvidenceItem,
    EvidenceUsage,
    InterviewPrepPack,
    JobAnalysis,
    JobOpportunity,
    JobPriorityScore,
    MatchReport,
    PdfExport,
    Resume,
    ResumeVersion,
)

T = TypeVar("T", bound=BaseModel)

COLLECTION_MODELS: Dict[str, Type[BaseModel]] = {
    "jobs": JobOpportunity,
    "analyses": JobAnalysis,
    "match_reports": MatchReport,
    "resumes": Resume,
    "versions": ResumeVersion,
    "suggestions": AiSuggestion,
    "strategy_reports": CareerStrategyReport,
    "job_priority_scores": JobPriorityScore,
    "interview_prep_packs": InterviewPrepPack,
    "evidence_items": EvidenceItem,
    "evidence_candidates": EvidenceCandidate,
    "evidence_usages": EvidenceUsage,
    "exports": PdfExport,
    "applications": Application,
    "application_events": ApplicationEvent,
    "ai_call_records": AiCallRecord,
    "ai_tasks": AiTask,
}


class PostgresStore:
    def __init__(self, database_url: str, table_name: str = "careerpilot_records"):
        self.database_url = database_url
        self.table_name = table_name

    def _connect(self):
        import psycopg

        try:
            return psycopg.connect(self.database_url)
        except psycopg.Error as exc:
            raise RuntimeError(f"Postgres 连接失败，已隐藏连接凭证：{exc.__class__.__name__}") from None

    def initialize(self) -> None:
        statement = f"""
        CREATE TABLE IF NOT EXISTS {self.table_name} (
          collection TEXT NOT NULL,
          id TEXT NOT NULL,
          payload JSONB NOT NULL,
          created_at TIMESTAMPTZ DEFAULT now(),
          updated_at TIMESTAMPTZ DEFAULT now(),
          PRIMARY KEY (collection, id)
        );
        CREATE INDEX IF NOT EXISTS idx_{self.table_name}_collection
          ON {self.table_name} (collection);
        """
        with self._connect() as connection:
            connection.execute(statement)

    def clear(self) -> None:
        with self._connect() as connection:
            connection.execute(f"DELETE FROM {self.table_name}")

    def load(self) -> ApiState:
        state = ApiState()
        with self._connect() as connection:
            rows = connection.execute(f"SELECT collection, payload FROM {self.table_name} ORDER BY created_at").fetchall()
        grouped: Dict[str, List[BaseModel]] = {collection: [] for collection in COLLECTION_MODELS}
        for collection, payload in rows:
            model = COLLECTION_MODELS.get(collection)
            if model:
                grouped[collection].append(model.model_validate(payload))
        for collection, values in grouped.items():
            setattr(state, collection, values)
        return state

    def save(self, state: ApiState) -> ApiState:
        with self._connect() as connection:
            for collection in COLLECTION_MODELS:
                connection.execute(f"DELETE FROM {self.table_name} WHERE collection = %s", (collection,))
                for item in getattr(state, collection):
                    self._upsert_with_connection(connection, collection, item)
        return state

    def list_items(self, collection: str) -> List[BaseModel]:
        return list(getattr(self.load(), collection))

    def get_item(self, collection: str, item_id: str) -> Optional[BaseModel]:
        model = COLLECTION_MODELS[collection]
        with self._connect() as connection:
            row = connection.execute(
                f"SELECT payload FROM {self.table_name} WHERE collection = %s AND id = %s",
                (collection, item_id),
            ).fetchone()
        return model.model_validate(row[0]) if row else None

    def upsert_item(self, collection: str, item: T) -> T:
        with self._connect() as connection:
            self._upsert_with_connection(connection, collection, item)
        return item

    def delete_item(self, collection: str, item_id: str) -> bool:
        with self._connect() as connection:
            result = connection.execute(
                f"DELETE FROM {self.table_name} WHERE collection = %s AND id = %s",
                (collection, item_id),
            )
            return result.rowcount > 0

    def update_item(self, collection: str, item_id: str, updater: Callable[[T], T]) -> Optional[T]:
        current = self.get_item(collection, item_id)
        if not current:
            return None
        updated = updater(current)
        self.upsert_item(collection, updated)
        return updated

    def _upsert_with_connection(self, connection, collection: str, item: BaseModel) -> None:
        from psycopg.types.json import Jsonb

        connection.execute(
            f"""
            INSERT INTO {self.table_name} (collection, id, payload, updated_at)
            VALUES (%s, %s, %s, now())
            ON CONFLICT (collection, id)
            DO UPDATE SET payload = EXCLUDED.payload, updated_at = now()
            """,
            (collection, item.id, Jsonb(item.model_dump(mode="json"))),
        )
