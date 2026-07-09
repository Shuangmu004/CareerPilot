from __future__ import annotations

import json
import socket
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse


class AiCacheError(RuntimeError):
    pass


class AiCache:
    enabled = False
    ttl_seconds = 1800
    last_error: Optional[str] = None
    hits = 0
    misses = 0
    writes = 0

    def get_json(self, key: str) -> Optional[Dict[str, Any]]:
        return None

    def set_json(self, key: str, value: Dict[str, Any], ttl_seconds: Optional[int] = None) -> None:
        return None

    def clear_namespace(self, namespace: str) -> int:
        return 0

    def health(self) -> Dict[str, Any]:
        return {
            "enabled": self.enabled,
            "status": "disabled" if not self.enabled else "ok",
            "ttl_seconds": self.ttl_seconds,
            "hits": self.hits,
            "misses": self.misses,
            "writes": self.writes,
            "last_error": self.last_error,
        }


class MemoryAiCache(AiCache):
    def __init__(self, enabled: bool = False, ttl_seconds: int = 1800, fail: bool = False):
        self.enabled = enabled
        self.ttl_seconds = ttl_seconds
        self.fail = fail
        self.last_error: Optional[str] = None
        self.hits = 0
        self.misses = 0
        self.writes = 0
        self._data: Dict[str, Dict[str, Any]] = {}

    def _check(self) -> None:
        if self.fail:
            self.last_error = "cache-unavailable"
            raise AiCacheError(self.last_error)

    def get_json(self, key: str) -> Optional[Dict[str, Any]]:
        if not self.enabled:
            return None
        self._check()
        value = self._data.get(key)
        if value is None:
            self.misses += 1
            return None
        self.hits += 1
        return value

    def set_json(self, key: str, value: Dict[str, Any], ttl_seconds: Optional[int] = None) -> None:
        if not self.enabled:
            return
        self._check()
        self._data[key] = value
        self.writes += 1

    def clear_namespace(self, namespace: str) -> int:
        if not self.enabled:
            return 0
        self._check()
        keys = [key for key in self._data if key.startswith(namespace)]
        for key in keys:
            self._data.pop(key, None)
        return len(keys)

    def health(self) -> Dict[str, Any]:
        status = super().health()
        if self.fail:
            status["status"] = "degraded"
        return status


class RedisAiCache(AiCache):
    def __init__(self, redis_url: Optional[str], enabled: bool = False, ttl_seconds: int = 1800):
        self.enabled = enabled and bool(redis_url)
        self.ttl_seconds = ttl_seconds
        self.last_error: Optional[str] = None
        self.hits = 0
        self.misses = 0
        self.writes = 0
        parsed = urlparse(redis_url or "")
        self.host = parsed.hostname
        self.port = parsed.port or 6379
        self.database = int(parsed.path.lstrip("/") or 0) if parsed.path else 0
        self.password = parsed.password

    def _send(self, *parts: str) -> Any:
        if not self.enabled or not self.host:
            return None
        try:
            with socket.create_connection((self.host, self.port), timeout=0.5) as sock:
                if self.password:
                    sock.sendall(self._encode(("AUTH", self.password)))
                    self._read_response(sock)
                if self.database:
                    sock.sendall(self._encode(("SELECT", str(self.database))))
                    self._read_response(sock)
                sock.sendall(self._encode(parts))
                return self._read_response(sock)
        except Exception as exc:
            self.last_error = exc.__class__.__name__
            raise AiCacheError(self.last_error) from None

    def _encode(self, parts: tuple[str, ...]) -> bytes:
        return ("*" + str(len(parts)) + "\r\n" + "".join(f"${len(part.encode('utf-8'))}\r\n{part}\r\n" for part in parts)).encode("utf-8")

    def _read_line(self, sock: socket.socket) -> bytes:
        chunks: List[bytes] = []
        while True:
            char = sock.recv(1)
            if not char:
                break
            chunks.append(char)
            if len(chunks) >= 2 and chunks[-2:] == [b"\r", b"\n"]:
                break
        return b"".join(chunks[:-2])

    def _read_exact(self, sock: socket.socket, size: int) -> bytes:
        chunks: List[bytes] = []
        remaining = size
        while remaining > 0:
            chunk = sock.recv(remaining)
            if not chunk:
                break
            chunks.append(chunk)
            remaining -= len(chunk)
        sock.recv(2)
        return b"".join(chunks)

    def _read_response(self, sock: socket.socket) -> Any:
        prefix = sock.recv(1)
        if not prefix:
            return None
        if prefix == b"$":
            length = int(self._read_line(sock).decode("utf-8"))
            if length == -1:
                return None
            return self._read_exact(sock, length).decode("utf-8", errors="replace")
        if prefix == b":":
            return int(self._read_line(sock).decode("utf-8"))
        if prefix == b"*":
            count = int(self._read_line(sock).decode("utf-8"))
            if count == -1:
                return None
            return [self._read_response(sock) for _ in range(count)]
        if prefix == b"+":
            return self._read_line(sock).decode("utf-8", errors="replace")
        if prefix == b"-":
            raise AiCacheError(self._read_line(sock).decode("utf-8", errors="replace"))
        return self._read_line(sock).decode("utf-8", errors="replace")

    def get_json(self, key: str) -> Optional[Dict[str, Any]]:
        if not self.enabled:
            return None
        raw = self._send("GET", key)
        if raw is None:
            self.misses += 1
            return None
        self.hits += 1
        try:
            value = json.loads(raw)
        except json.JSONDecodeError as exc:
            self.last_error = "invalid-cache-json"
            raise AiCacheError(self.last_error) from exc
        if not isinstance(value, dict):
            self.last_error = "invalid-cache-value"
            raise AiCacheError(self.last_error)
        return value

    def set_json(self, key: str, value: Dict[str, Any], ttl_seconds: Optional[int] = None) -> None:
        if not self.enabled:
            return
        self._send("SETEX", key, str(ttl_seconds or self.ttl_seconds), json.dumps(value, ensure_ascii=False))
        self.writes += 1

    def clear_namespace(self, namespace: str) -> int:
        if not self.enabled:
            return 0
        deleted = 0
        cursor = "0"
        pattern = f"{namespace}:*"
        while True:
            response = self._send("SCAN", cursor, "MATCH", pattern, "COUNT", "100")
            if not isinstance(response, list) or len(response) != 2:
                self.last_error = "invalid-scan-response"
                raise AiCacheError(self.last_error)
            cursor = str(response[0])
            keys = response[1] if isinstance(response[1], list) else []
            for key in keys:
                deleted += int(self._send("DEL", str(key)) or 0)
            if cursor == "0":
                break
        return deleted


def build_ai_cache(redis_url: Optional[str], enabled: bool = False, ttl_seconds: int = 1800) -> AiCache:
    return RedisAiCache(redis_url, enabled=enabled, ttl_seconds=ttl_seconds) if enabled else MemoryAiCache(enabled=False, ttl_seconds=ttl_seconds)
