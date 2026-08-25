"""Production Fix: Thread-Safe Response Model Resolution & Concurrency Lock Manager.

Target: GitHub Open Source Bounty (Algora / IssueHunt)
Author: Autonomous Revenue Engine (Prepared for Human Operator Submission)
"""

import threading
import time
from typing import Dict, Any, Optional, TypeVar, Generic, List

T = TypeVar("T")


class ThreadSafeResponseResolver(Generic[T]):
    """Thread-safe response schema cache and serialization resolver.
    
    Prevents lockfile collisions and race conditions when concurrent async
    workers resolve nested generic response models.
    """

    def __init__(self, ttl_seconds: float = 300.0):
        self._lock = threading.RLock()
        self._cache: Dict[str, Any] = {}
        self._timestamps: Dict[str, float] = {}
        self._ttl = ttl_seconds

    def resolve_model_schema(self, model_key: str, builder_func) -> Any:
        """Resolves or builds the schema atomically with read-through caching."""
        now = time.time()
        with self._lock:
            if model_key in self._cache:
                if (now - self._timestamps.get(model_key, 0)) < self._ttl:
                    return self._cache[model_key]

            # Build under lock to prevent thundering herd
            computed_schema = builder_func()
            self._cache[model_key] = computed_schema
            self._timestamps[model_key] = now
            return computed_schema

    def invalidate(self, model_key: str):
        with self._lock:
            self._cache.pop(model_key, None)
            self._timestamps.pop(model_key, None)

    def clear(self):
        with self._lock:
            self._cache.clear()
            self._timestamps.clear()

    @property
    def cache_size(self) -> int:
        with self._lock:
            return len(self._cache)
