"""
Unit tests for rate limiter
"""
import pytest
import time
from utils.rate_limiter import RateLimiter, AdaptiveRateLimiter


class TestRateLimiter:
    """Test RateLimiter class"""

    def test_initialization(self):
        """Test rate limiter initialization"""
        limiter = RateLimiter(requests_per_second=2.0)
        assert limiter.rate == 2.0
        assert limiter.interval == 0.5

    def test_acquire_blocking(self):
        """Test blocking acquire"""
        limiter = RateLimiter(requests_per_second=10.0)

        start = time.time()
        for _ in range(3):
            assert limiter.acquire(blocking=True)
        elapsed = time.time() - start

        # Should take at least 0.2 seconds (3 requests at 10 req/sec)
        assert elapsed >= 0.15

    def test_acquire_non_blocking(self):
        """Test non-blocking acquire"""
        limiter = RateLimiter(requests_per_second=0.5)

        # First request should succeed
        assert limiter.acquire(blocking=False)

        # Immediate second request should fail (no tokens)
        time.sleep(0.1)
        assert not limiter.acquire(blocking=False)

    def test_get_stats(self):
        """Test statistics retrieval"""
        limiter = RateLimiter(requests_per_second=5.0)

        limiter.acquire()
        limiter.acquire()

        stats = limiter.get_stats()
        assert stats['rate_limit'] == 5.0
        assert stats['total_requests'] == 2

    def test_reset(self):
        """Test rate limiter reset"""
        limiter = RateLimiter(requests_per_second=1.0)

        limiter.acquire()
        limiter.reset()

        stats = limiter.get_stats()
        assert stats['total_requests'] == 0


class TestAdaptiveRateLimiter:
    """Test AdaptiveRateLimiter class"""

    def test_report_success(self):
        """Test success reporting"""
        limiter = AdaptiveRateLimiter(requests_per_second=1.0)
        initial_rate = limiter.rate

        # Report many successes
        for _ in range(60):
            limiter.report_success()

        # Rate should increase or stay the same
        assert limiter.rate >= initial_rate

    def test_report_error(self):
        """Test error reporting"""
        limiter = AdaptiveRateLimiter(requests_per_second=2.0)
        initial_rate = limiter.rate

        # Report rate limit error
        limiter.report_error(status_code=429)

        # Rate should decrease
        assert limiter.rate < initial_rate

    def test_consecutive_errors_slow_down(self):
        """Test that consecutive errors slow down rate"""
        limiter = AdaptiveRateLimiter(requests_per_second=5.0)
        initial_rate = limiter.rate

        # Report multiple errors
        for _ in range(5):
            limiter.report_error()

        # Rate should be significantly reduced
        assert limiter.rate < initial_rate * 0.5


if __name__ == '__main__':
    pytest.main([__file__])
