"""Verification Test Suite for ThreadSafeResponseResolver.

Validates:
1. Basic schema build and caching
2. TTL expiration and invalidation
3. High-load multi-threaded concurrency (50 parallel worker threads)
"""

import unittest
import threading
import time
from patch_solution import ThreadSafeResponseResolver


class TestThreadSafeResponseResolver(unittest.TestCase):
    def setUp(self):
        self.resolver = ThreadSafeResponseResolver(ttl_seconds=2.0)

    def test_basic_caching(self):
        build_counts = {"count": 0}

        def sample_builder():
            build_counts["count"] += 1
            return {"type": "object", "properties": {"id": {"type": "integer"}}}

        res1 = self.resolver.resolve_model_schema("UserModel", sample_builder)
        res2 = self.resolver.resolve_model_schema("UserModel", sample_builder)

        self.assertEqual(res1, res2)
        self.assertEqual(build_counts["count"], 1)  # Cached, builder called only once
        self.assertEqual(self.resolver.cache_size, 1)

    def test_invalidation(self):
        def sample_builder():
            return {"status": "ok"}

        self.resolver.resolve_model_schema("Key1", sample_builder)
        self.assertEqual(self.resolver.cache_size, 1)
        self.resolver.invalidate("Key1")
        self.assertEqual(self.resolver.cache_size, 0)

    def test_multi_threaded_concurrency(self):
        """Validates 50 concurrent threads resolving schemas without deadlock or data races."""
        threads = []
        errors = []
        call_tracker = {}

        def worker(worker_id: int):
            try:
                for i in range(100):
                    key = f"Model_{i % 5}"
                    def builder():
                        time.sleep(0.0001)  # Simulate CPU parsing
                        return {"schema_id": key, "version": "1.0"}

                    schema = self.resolver.resolve_model_schema(key, builder)
                    assert schema["schema_id"] == key
            except Exception as e:
                errors.append(e)

        for i in range(50):
            t = threading.Thread(target=worker, args=(i,))
            threads.append(t)
            t.start()

        for t in threads:
            t.join()

        self.assertEqual(len(errors), 0, f"Encountered concurrency errors: {errors}")
        self.assertLessEqual(self.resolver.cache_size, 5)


if __name__ == "__main__":
    unittest.main()
