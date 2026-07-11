from __future__ import annotations

import hashlib
import json
import socket
import time
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse


class RedisRuntimeError(RuntimeError):
    pass


LUA_SCRIPTS: Dict[str, str] = {
    "claim_task": """
local task = redis.call('LPOP', KEYS[1])
if not task then return nil end
redis.call('HSET', KEYS[2], task, ARGV[1])
redis.call('EXPIRE', KEYS[2], ARGV[2])
return task
""".strip(),
    "concurrency_slot": """
local current = redis.call('INCR', KEYS[1])
if current == 1 then redis.call('EXPIRE', KEYS[1], ARGV[2]) end
if current > tonumber(ARGV[1]) then
  redis.call('DECR', KEYS[1])
  return 0
end
return 1
""".strip(),
}


class BaseRedisRuntime:
    def __init__(self, namespace: str = "careerpilot:local", enabled: bool = False, ttl_seconds: int = 1800):
        self.namespace = namespace.strip(":") or "careerpilot:local"
        self.enabled = enabled
        self.ttl_seconds = ttl_seconds
        self.last_error: Optional[str] = None
        self.hits = 0
        self.misses = 0
        self.writes = 0

    def ai_cache_key(self, provider: str, model: str, purpose: str, schema_version: str, input_hash: str) -> str:
        raw = json.dumps(
            {
                "provider": provider,
                "model": model,
                "purpose": purpose,
                "schema_version": schema_version,
                "input_hash": input_hash,
            },
            ensure_ascii=False,
            sort_keys=True,
        )
        digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()
        return f"{self.namespace}:ai-cache:{purpose}:{digest}"

    def get_json(self, key: str) -> Optional[Dict[str, Any]]:
        return None

    def set_json(self, key: str, value: Dict[str, Any], ttl_seconds: Optional[int] = None) -> None:
        return None

    def acquire_lock(self, name: str, ttl_seconds: int = 30) -> bool:
        return True

    def release_lock(self, name: str) -> None:
        return None

    def increment_rate_limit(self, name: str, limit: int, window_seconds: int) -> Dict[str, Any]:
        return {"allowed": True, "count": 1, "limit": limit, "window_seconds": window_seconds}

    def clear_namespace(self, suffix: str = "ai-cache") -> int:
        return 0

    def enqueue_task(self, task_id: str) -> None:
        return None

    def claim_task(self, worker_id: str, ttl_seconds: int = 60) -> Optional[str]:
        return None

    def ack_task(self, task_id: str) -> None:
        return None

    def requeue_task(self, task_id: str) -> None:
        return None

    def queue_depth(self) -> int:
        return 0

    def record_worker_heartbeat(self, worker_id: str) -> None:
        return None

    def worker_heartbeat(self) -> Dict[str, Any]:
        return {}

    def append_task_event(self, task_id: str, data: Dict[str, Any]) -> str:
        return "0-0"

    def read_task_events(self, task_id: str, after_id: Optional[str] = None, limit: int = 100) -> List[Dict[str, Any]]:
        return []

    def wait_task_events(self, task_id: str, after_id: Optional[str] = None, timeout_ms: int = 5000, limit: int = 100) -> List[Dict[str, Any]]:
        deadline = time.time() + max(timeout_ms, 0) / 1000
        while time.time() <= deadline:
            events = self.read_task_events(task_id, after_id=after_id, limit=limit)
            if events:
                return events
            time.sleep(0.1)
        return []

    def acquire_concurrency_slot(self, name: str, limit: int, ttl_seconds: int = 60) -> bool:
        return True

    def release_concurrency_slot(self, name: str) -> None:
        return None

    def health(self) -> Dict[str, Any]:
        return {
            "enabled": self.enabled,
            "status": "disabled" if not self.enabled else "ok",
            "namespace": self.namespace,
            "ttl_seconds": self.ttl_seconds,
            "hits": self.hits,
            "misses": self.misses,
            "writes": self.writes,
            "last_error": self.last_error,
        }


class MemoryRedisRuntime(BaseRedisRuntime):
    def __init__(self, namespace: str = "careerpilot:local", enabled: bool = True, ttl_seconds: int = 1800):
        super().__init__(namespace=namespace, enabled=enabled, ttl_seconds=ttl_seconds)
        self._data: Dict[str, tuple[Dict[str, Any], float]] = {}
        self._locks: Dict[str, float] = {}
        self._counters: Dict[str, tuple[int, float]] = {}
        self._queue: List[str] = []
        self._claimed: Dict[str, tuple[str, float]] = {}
        self._events: Dict[str, List[Dict[str, Any]]] = {}
        self._event_sequence = 0
        self._concurrency: Dict[str, List[float]] = {}

    def _expired(self, expires_at: float) -> bool:
        return expires_at <= time.time()

    def get_json(self, key: str) -> Optional[Dict[str, Any]]:
        current = self._data.get(key)
        if current is None:
            self.misses += 1
            return None
        value, expires_at = current
        if self._expired(expires_at):
            self._data.pop(key, None)
            self.misses += 1
            return None
        self.hits += 1
        return dict(value)

    def set_json(self, key: str, value: Dict[str, Any], ttl_seconds: Optional[int] = None) -> None:
        self._data[key] = (dict(value), time.time() + float(ttl_seconds or self.ttl_seconds))
        self.writes += 1

    def acquire_lock(self, name: str, ttl_seconds: int = 30) -> bool:
        key = f"{self.namespace}:lock:{name}"
        expires_at = self._locks.get(key)
        if expires_at and not self._expired(expires_at):
            return False
        self._locks[key] = time.time() + ttl_seconds
        return True

    def release_lock(self, name: str) -> None:
        self._locks.pop(f"{self.namespace}:lock:{name}", None)

    def increment_rate_limit(self, name: str, limit: int, window_seconds: int) -> Dict[str, Any]:
        key = f"{self.namespace}:rate:{name}"
        now = time.time()
        count, expires_at = self._counters.get(key, (0, now + window_seconds))
        if expires_at <= now:
            count, expires_at = 0, now + window_seconds
        count += 1
        self._counters[key] = (count, expires_at)
        return {
            "allowed": count <= limit,
            "count": count,
            "limit": limit,
            "window_seconds": window_seconds,
            "reset_seconds": max(int(expires_at - now), 0),
        }

    def clear_namespace(self, suffix: str = "ai-cache") -> int:
        prefix = f"{self.namespace}:{suffix}:"
        keys = [key for key in self._data if key.startswith(prefix)]
        for key in keys:
            self._data.pop(key, None)
        return len(keys)

    def enqueue_task(self, task_id: str) -> None:
        if task_id not in self._queue:
            self._queue.append(task_id)

    def claim_task(self, worker_id: str, ttl_seconds: int = 60) -> Optional[str]:
        now = time.time()
        self._claimed = {
            task_id: (current_worker, expires_at)
            for task_id, (current_worker, expires_at) in self._claimed.items()
            if expires_at > now
        }
        while self._queue:
            task_id = self._queue.pop(0)
            if task_id in self._claimed:
                continue
            self._claimed[task_id] = (worker_id, now + ttl_seconds)
            return task_id
        return None

    def ack_task(self, task_id: str) -> None:
        self._claimed.pop(task_id, None)
        self._queue = [current for current in self._queue if current != task_id]

    def requeue_task(self, task_id: str) -> None:
        self._claimed.pop(task_id, None)
        self.enqueue_task(task_id)

    def queue_depth(self) -> int:
        return len(self._queue)

    def record_worker_heartbeat(self, worker_id: str) -> None:
        self.set_json(
            f"{self.namespace}:ai-task-worker-heartbeat",
            {"worker_id": worker_id, "heartbeat_at": time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime())},
            ttl_seconds=max(30, self.ttl_seconds),
        )

    def worker_heartbeat(self) -> Dict[str, Any]:
        return self.get_json(f"{self.namespace}:ai-task-worker-heartbeat") or {}

    def append_task_event(self, task_id: str, data: Dict[str, Any]) -> str:
        self._event_sequence += 1
        event_id = f"{int(time.time() * 1000)}-{self._event_sequence}"
        events = self._events.setdefault(task_id, [])
        events.append({"id": event_id, "data": dict(data)})
        self.writes += 1
        return event_id

    def read_task_events(self, task_id: str, after_id: Optional[str] = None, limit: int = 100) -> List[Dict[str, Any]]:
        events = self._events.get(task_id, [])
        if after_id:
            events = [event for event in events if event["id"] > after_id]
        return [dict(event) for event in events[:limit]]

    def wait_task_events(self, task_id: str, after_id: Optional[str] = None, timeout_ms: int = 5000, limit: int = 100) -> List[Dict[str, Any]]:
        deadline = time.time() + max(timeout_ms, 0) / 1000
        while time.time() <= deadline:
            events = self.read_task_events(task_id, after_id=after_id, limit=limit)
            if events:
                return events
            time.sleep(0.05)
        return []

    def acquire_concurrency_slot(self, name: str, limit: int, ttl_seconds: int = 60) -> bool:
        key = f"{self.namespace}:concurrency:{name}"
        now = time.time()
        active = [expires_at for expires_at in self._concurrency.get(key, []) if expires_at > now]
        if len(active) >= limit:
            self._concurrency[key] = active
            return False
        active.append(now + ttl_seconds)
        self._concurrency[key] = active
        return True

    def release_concurrency_slot(self, name: str) -> None:
        key = f"{self.namespace}:concurrency:{name}"
        active = self._concurrency.get(key, [])
        if active:
            active.pop(0)
        self._concurrency[key] = active

    def health(self) -> Dict[str, Any]:
        status = super().health()
        status["status"] = "memory-fallback" if self.enabled else "disabled"
        status["queue_depth"] = self.queue_depth()
        return status


class RedisRuntime(BaseRedisRuntime):
    def __init__(self, redis_url: str, namespace: str = "careerpilot:local", ttl_seconds: int = 1800):
        super().__init__(namespace=namespace, enabled=bool(redis_url), ttl_seconds=ttl_seconds)
        parsed = urlparse(redis_url)
        self.host = parsed.hostname
        self.port = parsed.port or 6379
        self.database = int(parsed.path.lstrip("/") or 0) if parsed.path else 0
        self.password = parsed.password
        self.command_timeout = 2.0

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
        if prefix == b"$":
            length = int(self._read_line(sock).decode("utf-8"))
            if length == -1:
                return None
            return self._read_exact(sock, length).decode("utf-8", errors="replace")
        if prefix == b":":
            return int(self._read_line(sock).decode("utf-8"))
        if prefix == b"*":
            count = int(self._read_line(sock).decode("utf-8"))
            return [self._read_response(sock) for _ in range(count)]
        if prefix == b"+":
            return self._read_line(sock).decode("utf-8", errors="replace")
        if prefix == b"-":
            raise RedisRuntimeError(self._read_line(sock).decode("utf-8", errors="replace"))
        return None

    def _send(self, *parts: str, timeout: Optional[float] = None) -> Any:
        if not self.enabled or not self.host:
            return None
        effective_timeout = timeout if timeout is not None else self.command_timeout
        try:
            with socket.create_connection((self.host, self.port), timeout=effective_timeout) as sock:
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
            raise RedisRuntimeError(self.last_error) from None

    def get_json(self, key: str) -> Optional[Dict[str, Any]]:
        raw = self._send("GET", key)
        if raw is None:
            self.misses += 1
            return None
        self.hits += 1
        value = json.loads(raw)
        if not isinstance(value, dict):
            raise RedisRuntimeError("invalid-cache-value")
        return value

    def set_json(self, key: str, value: Dict[str, Any], ttl_seconds: Optional[int] = None) -> None:
        self._send("SETEX", key, str(ttl_seconds or self.ttl_seconds), json.dumps(value, ensure_ascii=False))
        self.writes += 1

    def acquire_lock(self, name: str, ttl_seconds: int = 30) -> bool:
        result = self._send("SET", f"{self.namespace}:lock:{name}", "1", "NX", "EX", str(ttl_seconds))
        return result == "OK"

    def release_lock(self, name: str) -> None:
        self._send("DEL", f"{self.namespace}:lock:{name}")

    def increment_rate_limit(self, name: str, limit: int, window_seconds: int) -> Dict[str, Any]:
        key = f"{self.namespace}:rate:{name}"
        count = int(self._send("INCR", key) or 0)
        if count == 1:
            self._send("EXPIRE", key, str(window_seconds))
        return {"allowed": count <= limit, "count": count, "limit": limit, "window_seconds": window_seconds}

    def clear_namespace(self, suffix: str = "ai-cache") -> int:
        deleted = 0
        cursor = "0"
        pattern = f"{self.namespace}:{suffix}:*"
        while True:
            response = self._send("SCAN", cursor, "MATCH", pattern, "COUNT", "100")
            if not isinstance(response, list) or len(response) != 2:
                raise RedisRuntimeError("invalid-scan-response")
            cursor = str(response[0])
            for key in response[1] if isinstance(response[1], list) else []:
                deleted += int(self._send("DEL", str(key)) or 0)
            if cursor == "0":
                break
        return deleted

    def _queue_key(self) -> str:
        return f"{self.namespace}:ai-task-queue"

    def _claimed_key(self) -> str:
        return f"{self.namespace}:ai-task-claimed"

    def _stream_key(self, task_id: str) -> str:
        return f"{self.namespace}:ai-task-events:{task_id}"

    def enqueue_task(self, task_id: str) -> None:
        self._send("RPUSH", self._queue_key(), task_id)

    def claim_task(self, worker_id: str, ttl_seconds: int = 60) -> Optional[str]:
        task_id = self._send(
            "EVAL",
            LUA_SCRIPTS["claim_task"],
            "2",
            self._queue_key(),
            self._claimed_key(),
            worker_id,
            str(ttl_seconds),
        )
        if task_id:
            return str(task_id)
        return str(task_id) if task_id else None

    def ack_task(self, task_id: str) -> None:
        self._send("HDEL", self._claimed_key(), task_id)

    def requeue_task(self, task_id: str) -> None:
        self.ack_task(task_id)
        self.enqueue_task(task_id)

    def queue_depth(self) -> int:
        return int(self._send("LLEN", self._queue_key()) or 0)

    def record_worker_heartbeat(self, worker_id: str) -> None:
        self.set_json(
            f"{self.namespace}:ai-task-worker-heartbeat",
            {"worker_id": worker_id, "heartbeat_at": time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime())},
            ttl_seconds=max(30, self.ttl_seconds),
        )

    def worker_heartbeat(self) -> Dict[str, Any]:
        return self.get_json(f"{self.namespace}:ai-task-worker-heartbeat") or {}

    def append_task_event(self, task_id: str, data: Dict[str, Any]) -> str:
        event_id = self._send("XADD", self._stream_key(task_id), "*", "data", json.dumps(data, ensure_ascii=False))
        self.writes += 1
        return str(event_id)

    def read_task_events(self, task_id: str, after_id: Optional[str] = None, limit: int = 100) -> List[Dict[str, Any]]:
        start = f"({after_id}" if after_id else "-"
        response = self._send("XRANGE", self._stream_key(task_id), start, "+", "COUNT", str(limit))
        return self._parse_stream_events(response)

    def wait_task_events(self, task_id: str, after_id: Optional[str] = None, timeout_ms: int = 5000, limit: int = 100) -> List[Dict[str, Any]]:
        start = after_id or "$"
        response = self._send(
            "XREAD",
            "BLOCK",
            str(max(timeout_ms, 1)),
            "COUNT",
            str(limit),
            "STREAMS",
            self._stream_key(task_id),
            start,
            timeout=max(timeout_ms / 1000 + 0.5, 1),
        )
        if not isinstance(response, list) or not response:
            return []
        stream = response[0]
        if not isinstance(stream, list) or len(stream) != 2:
            return []
        return self._parse_stream_events(stream[1])

    def _parse_stream_events(self, response: Any) -> List[Dict[str, Any]]:
        events: List[Dict[str, Any]] = []
        if not isinstance(response, list):
            return events
        for item in response:
            if not isinstance(item, list) or len(item) != 2:
                continue
            fields = item[1]
            raw_data = None
            if isinstance(fields, list):
                for index in range(0, len(fields), 2):
                    if fields[index] == "data":
                        raw_data = fields[index + 1]
                        break
            events.append({"id": str(item[0]), "data": json.loads(raw_data or "{}")})
        return events

    def acquire_concurrency_slot(self, name: str, limit: int, ttl_seconds: int = 60) -> bool:
        result = self._send(
            "EVAL",
            LUA_SCRIPTS["concurrency_slot"],
            "1",
            f"{self.namespace}:concurrency:{name}",
            str(limit),
            str(ttl_seconds),
        )
        return int(result or 0) == 1

    def release_concurrency_slot(self, name: str) -> None:
        self._send("DECR", f"{self.namespace}:concurrency:{name}")


def build_redis_runtime(
    redis_url: Optional[str],
    app_env: str = "local",
    namespace: Optional[str] = None,
    required: bool = False,
    ttl_seconds: int = 1800,
) -> BaseRedisRuntime:
    ns = namespace or f"careerpilot:{app_env}"
    if redis_url:
        return RedisRuntime(redis_url, namespace=ns, ttl_seconds=ttl_seconds)
    if app_env == "production" and required:
        runtime = MemoryRedisRuntime(namespace=ns, enabled=False, ttl_seconds=ttl_seconds)
        runtime.last_error = "redis-required-but-not-configured"
        return runtime
    return MemoryRedisRuntime(namespace=ns, enabled=True, ttl_seconds=ttl_seconds)
