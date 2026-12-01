from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any


class DataCache:
    """Small on-disk cache for normalized market data."""

    def __init__(self, cache_dir: str | Path = ".cache", ttl_hours: int = 24) -> None:
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.ttl = timedelta(hours=ttl_hours)

    def _namespace_path(self, namespace: str) -> Path:
        path = self.cache_dir / namespace
        path.mkdir(parents=True, exist_ok=True)
        return path

    def _cache_file(self, namespace: str, key: str) -> Path:
        digest = hashlib.sha256(key.encode("utf-8")).hexdigest()
        return self._namespace_path(namespace) / f"{digest}.json"

    def get(self, namespace: str, key: str, default: Any = None) -> Any:
        path = self._cache_file(namespace, key)
        if not path.exists():
            return default

        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            path.unlink(missing_ok=True)
            return default

        expires_at = payload.get("expires_at")
        if expires_at is None:
            return payload.get("value", default)

        if datetime.fromisoformat(expires_at) < datetime.now(UTC):
            path.unlink(missing_ok=True)
            return default

        return payload.get("value", default)

    def set(self, namespace: str, key: str, value: Any, ttl_hours: float | None = None) -> None:
        expires_at = datetime.now(UTC) + timedelta(
            hours=ttl_hours or self.ttl.total_seconds() / 3600
        )
        payload = {"value": value, "expires_at": expires_at.isoformat()}
        path = self._cache_file(namespace, key)
        path.write_text(json.dumps(payload, ensure_ascii=True, sort_keys=True), encoding="utf-8")

    def invalidate(self, namespace: str, key: str) -> None:
        self._cache_file(namespace, key).unlink(missing_ok=True)
