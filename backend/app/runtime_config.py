import os
from pathlib import Path
import socket
import time
from typing import Any, Dict, Optional
from urllib.parse import urlparse

from .ai_engine import _load_dotenv, _env, load_ai_config


PROJECT_ROOT = Path(__file__).resolve().parents[2]
FRONTEND_DIST = PROJECT_ROOT / "frontend" / "dist"
FRONTEND_INDEX = FRONTEND_DIST / "index.html"
FRONTEND_ASSETS = FRONTEND_DIST / "assets"
EXPORTS_DIR = PROJECT_ROOT / "backend" / "exports"


def _int_or_default(value: Optional[str], default: int) -> int:
    if not value:
        return default
    try:
        return int(value)
    except ValueError:
        return default


def _database_config(dotenv: Dict[str, str]) -> Dict[str, Any]:
    database_url = _env("DATABASE_URL", dotenv)
    parsed = urlparse(database_url) if database_url else None
    host = _env("POSTGRES_HOST", dotenv) or (parsed.hostname if parsed else None)
    port = _int_or_default(_env("POSTGRES_PORT", dotenv) or (str(parsed.port) if parsed and parsed.port else None), 5432)
    database = _env("POSTGRES_DB", dotenv) or (parsed.path.lstrip("/") if parsed and parsed.path else None)
    user = _env("POSTGRES_USER", dotenv) or (parsed.username if parsed else None)
    configured = bool(host and database and user and (_env("POSTGRES_PASSWORD", dotenv) or (parsed.password if parsed else None)))
    return {
        "configured": configured,
        "host": host,
        "port": port,
        "database": database,
        "user": user,
    }


def _redis_config(dotenv: Dict[str, str]) -> Dict[str, Any]:
    redis_url = _env("REDIS_URL", dotenv)
    parsed = urlparse(redis_url) if redis_url else None
    host = _env("REDIS_HOST", dotenv) or (parsed.hostname if parsed else None)
    port = _int_or_default(_env("REDIS_PORT", dotenv) or (str(parsed.port) if parsed and parsed.port else None), 6379)
    database = _int_or_default(parsed.path.lstrip("/") if parsed and parsed.path else None, 0)
    return {
        "configured": bool(host),
        "host": host,
        "port": port,
        "database": database,
        "runtime": "redis" if host else "memory-fallback",
        "uses": ["ai-cache", "ai-locks", "ai-rate-limit"],
        "required": (_env("REDIS_REQUIRED", dotenv, "false") or "false").lower() in {"1", "true", "yes", "on"},
    }


def runtime_config_status() -> Dict[str, Any]:
    dotenv = _load_dotenv()
    ai_config = load_ai_config()
    store_mode = (_env("CAREERPILOT_STORE", dotenv, "json") or "json").lower()
    database_url = _env("DATABASE_URL", dotenv)
    postgres_enabled = store_mode == "postgres" and bool(database_url)
    database = _database_config(dotenv)
    redis = _redis_config(dotenv)
    environment = _env("APP_ENV", dotenv, os.getenv("ENV", "local"))
    ai_provider_allowed = ai_config.provider not in {"mock", "mock-fail", "mock-invalid"}
    ai_key_ready = bool(ai_config.api_key)
    ai_output_strict = ai_config.output_mode == "strict"
    redis_required = bool(redis.get("required"))
    frontend_index_exists = FRONTEND_INDEX.exists()
    frontend_assets_exists = FRONTEND_ASSETS.exists() and any(FRONTEND_ASSETS.iterdir())
    export_directory_exists = EXPORTS_DIR.exists()
    export_directory_writable = _directory_writable(EXPORTS_DIR)
    readiness_checks = {
        "postgres": {
            "ok": postgres_enabled and database["configured"],
            "detail": "Postgres relational business store is configured" if postgres_enabled and database["configured"] else "Production requires CAREERPILOT_STORE=postgres and DATABASE_URL",
        },
        "redis": {
            "ok": bool(redis.get("configured")) or not redis_required,
            "detail": "Redis runtime configured" if redis.get("configured") else "Redis runtime is using local memory fallback",
        },
        "ai_provider": {
            "ok": ai_provider_allowed,
            "detail": ai_config.provider,
        },
        "ai_key": {
            "ok": ai_key_ready,
            "detail": "configured" if ai_key_ready else "missing",
        },
        "ai_output_mode": {
            "ok": ai_output_strict,
            "detail": ai_config.output_mode,
        },
        "frontend_build": {
            "ok": frontend_index_exists,
            "detail": "frontend/dist/index.html exists" if frontend_index_exists else "run npm run build before packaged deployment",
        },
        "static_assets": {
            "ok": frontend_assets_exists,
            "detail": "frontend assets exist" if frontend_assets_exists else "frontend/dist/assets is missing or empty",
        },
        "export_directory": {
            "ok": export_directory_writable,
            "detail": "export directory is writable" if export_directory_writable else "backend/exports is not writable",
        },
    }
    return {
        "app": {
            "host": _env("APP_HOST", dotenv, "localhost"),
            "api_url": _env("VITE_API_URL", dotenv, "http://localhost:8080/api"),
            "environment": environment,
        },
        "database": database,
        "redis": redis,
        "ai": {
            "provider": ai_config.provider,
            "model": ai_config.model,
            "configured": bool(ai_config.api_key),
            "output_mode": ai_config.output_mode,
        },
        "storage": {
            "mode": "postgres-relational" if postgres_enabled else "json",
            "database_migration": "enabled" if postgres_enabled else "not-enabled",
            "postgres_enabled": postgres_enabled,
            "postgres_relational": postgres_enabled,
        },
        "frontend": {
            "index_exists": frontend_index_exists,
            "assets_exists": frontend_assets_exists,
        },
        "exports": {
            "configured": export_directory_exists,
            "writable": export_directory_writable,
        },
        "production_readiness": {
            "required": str(environment).lower() == "production",
            "ready": all(item["ok"] for item in readiness_checks.values()),
            "checks": readiness_checks,
        },
    }


def _directory_writable(path: Path) -> bool:
    try:
        path.mkdir(parents=True, exist_ok=True)
        probe = path / ".write-check"
        probe.write_text("ok", encoding="utf-8")
        probe.unlink(missing_ok=True)
        return True
    except Exception:
        return False


def runtime_health_status(timeout_seconds: float = 0.8) -> Dict[str, Any]:
    started = time.monotonic()
    status = runtime_config_status()

    def tcp_check(host: Optional[str], port: Optional[int]) -> Dict[str, Any]:
        if not host or not port:
            return {"configured": False, "status": "not-configured", "duration_ms": 0}
        check_started = time.monotonic()
        try:
            with socket.create_connection((host, port), timeout=timeout_seconds):
                return {"configured": True, "status": "ok", "duration_ms": int((time.monotonic() - check_started) * 1000)}
        except Exception as exc:
            return {
                "configured": True,
                "status": "degraded",
                "duration_ms": int((time.monotonic() - check_started) * 1000),
                "error": exc.__class__.__name__,
            }

    database = status["database"]
    redis = status["redis"]
    ai = status["ai"]
    exports = status["exports"]
    return {
        "postgres": tcp_check(database.get("host"), database.get("port")),
        "redis": {
            **tcp_check(redis.get("host"), redis.get("port")),
            "runtime": redis.get("runtime"),
            "uses": redis.get("uses", []),
        },
        "ai": {
            "configured": ai.get("configured", False),
            "status": "configured" if ai.get("configured") else "not-configured",
            "provider": ai.get("provider"),
            "model": ai.get("model"),
        },
        "exports": {
            "configured": exports.get("configured", False),
            "status": "ok" if exports.get("writable") else "degraded",
            "writable": exports.get("writable", False),
        },
        "duration_ms": int((time.monotonic() - started) * 1000),
    }


def cors_origins() -> list[str]:
    dotenv = _load_dotenv()
    app_host = _env("APP_HOST", dotenv)
    configured = _env("FRONTEND_ORIGINS", dotenv)
    origins = {
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:5174",
        "http://127.0.0.1:5174",
        "http://localhost:5175",
        "http://127.0.0.1:5175",
        "http://localhost:5176",
        "http://127.0.0.1:5176",
        "http://localhost:8080",
        "http://127.0.0.1:8080",
    }
    if app_host:
        origins.update(
            {
                f"http://{app_host}:5173",
                f"http://{app_host}:5174",
                f"http://{app_host}:5175",
                f"http://{app_host}:5176",
            }
        )
    if configured:
        origins.update(item.strip() for item in configured.split(",") if item.strip())
    return sorted(origins)
