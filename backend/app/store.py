import json
import time
from pathlib import Path
from threading import RLock
from typing import Callable, List, Optional, Protocol, TypeVar

from pydantic import BaseModel

from .schemas import ApiState

T = TypeVar("T", bound=BaseModel)


class BaseStore(Protocol):
    def load(self) -> ApiState:
        ...

    def save(self, state: ApiState) -> ApiState:
        ...

    def list_items(self, collection: str) -> List[BaseModel]:
        ...

    def get_item(self, collection: str, item_id: str) -> Optional[BaseModel]:
        ...

    def upsert_item(self, collection: str, item: T) -> T:
        ...

    def delete_item(self, collection: str, item_id: str) -> bool:
        ...

    def update_item(self, collection: str, item_id: str, updater: Callable[[T], T]) -> Optional[T]:
        ...


class JsonStore:
    def __init__(self, path: Path):
        self.path = path
        self._lock = RLock()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if not self.path.exists():
            self.save(ApiState())

    def load(self) -> ApiState:
        with self._lock:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
            return ApiState.model_validate(raw)

    def save(self, state: ApiState) -> ApiState:
        with self._lock:
            payload = state.model_dump_json(indent=2)
            last_error: Optional[OSError] = None
            for attempt in range(5):
                tmp_path = self.path.with_suffix(f"{self.path.suffix}.{attempt}.{id(self)}.tmp")
                try:
                    tmp_path.write_text(payload, encoding="utf-8")
                    tmp_path.replace(self.path)
                    return state
                except OSError as exc:
                    last_error = exc
                    try:
                        if tmp_path.exists():
                            tmp_path.unlink()
                    except OSError:
                        pass
                    time.sleep(0.025 * (attempt + 1))
            if last_error:
                raise last_error
            return state

    def list_items(self, collection: str) -> List[BaseModel]:
        with self._lock:
            return list(getattr(self.load(), collection))

    def get_item(self, collection: str, item_id: str) -> Optional[BaseModel]:
        with self._lock:
            for item in getattr(self.load(), collection):
                if item.id == item_id:
                    return item
            return None

    def upsert_item(self, collection: str, item: T) -> T:
        with self._lock:
            state = self.load()
            items = list(getattr(state, collection))
            for index, current in enumerate(items):
                if current.id == item.id:
                    items[index] = item
                    setattr(state, collection, items)
                    self.save(state)
                    return item
            items.append(item)
            setattr(state, collection, items)
            self.save(state)
            return item

    def delete_item(self, collection: str, item_id: str) -> bool:
        with self._lock:
            state = self.load()
            items = list(getattr(state, collection))
            next_items = [item for item in items if item.id != item_id]
            if len(next_items) == len(items):
                return False
            setattr(state, collection, next_items)
            self.save(state)
            return True

    def update_item(self, collection: str, item_id: str, updater: Callable[[T], T]) -> Optional[T]:
        with self._lock:
            state = self.load()
            items = list(getattr(state, collection))
            for index, current in enumerate(items):
                if current.id == item_id:
                    updated = updater(current)
                    items[index] = updated
                    setattr(state, collection, items)
                    self.save(state)
                    return updated
            return None


def choose_store(json_path: Path) -> BaseStore:
    from .ai_engine import _load_dotenv, _env

    dotenv = _load_dotenv()
    app_env = (_env("APP_ENV", dotenv) or _env("ENV", dotenv) or "local").lower()
    store_mode = (_env("CAREERPILOT_STORE", dotenv, "json") or "json").lower()
    database_url = _env("DATABASE_URL", dotenv)
    if app_env == "production" and (store_mode != "postgres" or not database_url):
        raise RuntimeError("Production requires Postgres business storage; JSON fallback is disabled")
    if store_mode == "postgres" and database_url:
        try:
            from .postgres_relational_store import PostgresRelationalStore

            store = PostgresRelationalStore(database_url)
            store.initialize()
            return store
        except Exception:
            if app_env == "production":
                raise RuntimeError("Production Postgres relational initialization failed; JSON fallback is disabled") from None
            return JsonStore(json_path)
    return JsonStore(json_path)
