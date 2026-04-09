"""
Rate limiter to ensure ethical scraping and prevent overwhelming target servers
"""
import time
from threading import Lock
from collections import deque
from typing import Optional


class RateLimiter:
    """
    Token bucket rate limiter for controlling request frequency
    """

    def __init__(self, requests_per_second: float = 1.0, burst_size: Optional[int] = None):
        """
        Initialize rate limiter

        Args:
            requests_per_second: Maximum requests allowed per second
            burst_size: Maximum burst size (defaults to requests_per_second * 2)
        """
        if requests_per_second <= 0:
            raise ValueError("requests_per_second must be positive")

        self.rate = requests_per_second
        self.interval = 1.0 / requests_per_second
        self.burst_size = burst_size or int(requests_per_second * 2)

        self.tokens = self.burst_size
        self.last_update = time.time()
        self.lock = Lock()

        # Track request history for statistics
        self.request_times = deque(maxlen=1000)

    def acquire(self, blocking: bool = True, timeout: Optional[float] = None) -> bool:
        """
        Acquire permission to make a request

        Args:
            blocking: If True, wait until a token is available
            timeout: Maximum time to wait (only used if blocking=True)

        Returns:
            True if permission granted, False otherwise
        """
        start_time = time.time()

        while True:
            with self.lock:
                self._refill_tokens()

                if self.tokens >= 1:
                    self.tokens -= 1
                    self.request_times.append(time.time())
                    return True

                if not blocking:
                    return False

                if timeout is not None and (time.time() - start_time) >= timeout:
                    return False

            # Wait before trying again
            time.sleep(min(0.1, self.interval))

    def _refill_tokens(self):
        """Refill tokens based on elapsed time"""
        now = time.time()
        elapsed = now - self.last_update

        # Add tokens based on elapsed time
        tokens_to_add = elapsed * self.rate
        self.tokens = min(self.burst_size, self.tokens + tokens_to_add)
        self.last_update = now

    def get_stats(self) -> dict:
        """Get statistics about rate limiting"""
        with self.lock:
            recent_requests = len([
                t for t in self.request_times
                if time.time() - t < 60
            ])

            return {
                "rate_limit": self.rate,
                "current_tokens": self.tokens,
                "burst_size": self.burst_size,
                "total_requests": len(self.request_times),
                "requests_last_minute": recent_requests,
            }

    def reset(self):
        """Reset the rate limiter"""
        with self.lock:
            self.tokens = self.burst_size
            self.last_update = time.time()
            self.request_times.clear()


class AdaptiveRateLimiter(RateLimiter):
    """
    Rate limiter that adapts based on server responses
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.initial_rate = self.rate
        self.consecutive_errors = 0
        self.consecutive_successes = 0

    def report_success(self):
        """Report a successful request"""
        with self.lock:
            self.consecutive_errors = 0
            self.consecutive_successes += 1

            # Gradually increase rate after many successes
            if self.consecutive_successes >= 50 and self.rate < self.initial_rate:
                self.rate = min(self.initial_rate, self.rate * 1.1)
                self.interval = 1.0 / self.rate

    def report_error(self, status_code: Optional[int] = None):
        """
        Report a failed request

        Args:
            status_code: HTTP status code if applicable
        """
        with self.lock:
            self.consecutive_successes = 0
            self.consecutive_errors += 1

            # Rate limit or server error - slow down significantly
            if status_code in (429, 503, 504):
                self.rate = max(0.1, self.rate * 0.5)
                self.interval = 1.0 / self.rate
                self.tokens = 0  # Force waiting

            # Other errors - slow down gradually
            elif self.consecutive_errors >= 3:
                self.rate = max(0.5, self.rate * 0.8)
                self.interval = 1.0 / self.rate
