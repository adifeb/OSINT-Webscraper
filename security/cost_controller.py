"""
Cost Controller - Layer 7 of Defense
=====================================
Prevents cost-based DoS attacks through rate limiting, budgets, and caching.
"""

import time
import hashlib
import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, Optional, Tuple
from dataclasses import dataclass


@dataclass
class CostLimits:
    """Cost and rate limits configuration."""
    max_requests_per_minute: int = 10
    max_requests_per_hour: int = 500
    max_requests_per_day: int = 5000
    max_cost_per_hour_usd: float = 1.00
    max_cost_per_day_usd: float = 5.00
    max_tokens_per_request: int = 2000
    cache_ttl_seconds: int = 3600  # 1 hour


class CostController:
    """
    Controls costs through rate limiting, budgeting, and caching.

    Features:
    - Per-minute/hour/day rate limits
    - Daily cost budgets
    - Response caching to avoid redundant calls
    - Token limits per request
    - Cost estimation before processing
    """

    def __init__(
        self,
        limits: Optional[CostLimits] = None,
        storage_dir: str = ".osint_cache"
    ):
        """
        Initialize cost controller.

        Args:
            limits: Cost limits configuration
            storage_dir: Directory for persistent storage
        """
        self.limits = limits or CostLimits()
        self.storage_dir = Path(storage_dir)
        self.storage_dir.mkdir(parents=True, exist_ok=True)

        # Storage files
        self.rate_limit_file = self.storage_dir / "rate_limits.json"
        self.cost_tracking_file = self.storage_dir / "cost_tracking.json"
        self.cache_dir = self.storage_dir / "response_cache"
        self.cache_dir.mkdir(exist_ok=True)

        # Load existing data
        self.rate_data = self._load_rate_data()
        self.cost_data = self._load_cost_data()

    def check_and_record_request(self) -> Dict:
        """
        Check if request is allowed and record it.

        Returns:
            dict with allowed status and usage info
        """
        now = datetime.now()

        # Get current usage
        usage = self._get_usage()

        # Check per-minute limit
        if usage['requests_last_minute'] >= self.limits.max_requests_per_minute:
            return {
                'allowed': False,
                'reason': 'Per-minute rate limit exceeded',
                'retry_after_seconds': self._calculate_retry_time(usage, 'minute'),
                'usage': usage
            }

        # Check per-hour limit
        if usage['requests_last_hour'] >= self.limits.max_requests_per_hour:
            return {
                'allowed': False,
                'reason': 'Hourly rate limit exceeded',
                'retry_after_seconds': self._calculate_retry_time(usage, 'hour'),
                'usage': usage
            }

        # Check per-day limit
        if usage['requests_today'] >= self.limits.max_requests_per_day:
            return {
                'allowed': False,
                'reason': 'Daily request limit exceeded',
                'retry_after_seconds': self._calculate_retry_time(usage, 'day'),
                'usage': usage
            }

        # Check hourly cost limit
        if usage['cost_last_hour_usd'] >= self.limits.max_cost_per_hour_usd:
            return {
                'allowed': False,
                'reason': f"Hourly cost limit exceeded (${usage['cost_last_hour_usd']:.2f})",
                'retry_after_seconds': self._calculate_retry_time(usage, 'hour'),
                'usage': usage
            }

        # Check daily cost limit
        if usage['cost_today_usd'] >= self.limits.max_cost_per_day_usd:
            return {
                'allowed': False,
                'reason': f"Daily cost limit exceeded (${usage['cost_today_usd']:.2f})",
                'retry_after_seconds': self._calculate_retry_time(usage, 'day'),
                'usage': usage
            }

        # Record this request
        self._record_request(now)

        return {
            'allowed': True,
            'usage': usage
        }

    def record_cost(
        self,
        input_tokens: int,
        output_tokens: int,
        model: str = "claude-sonnet-4-5"
    ):
        """
        Record API call cost.

        Args:
            input_tokens: Number of input tokens
            output_tokens: Number of output tokens
            model: Model name for pricing
        """
        # Pricing (as of 2024)
        pricing = {
            'claude-sonnet-4-5': {
                'input_per_1m': 3.00,   # $3/1M input tokens
                'output_per_1m': 15.00  # $15/1M output tokens
            },
            'claude-haiku-3-5': {
                'input_per_1m': 0.80,
                'output_per_1m': 4.00
            }
        }

        model_pricing = pricing.get(model, pricing['claude-sonnet-4-5'])

        cost_input = (input_tokens / 1_000_000) * model_pricing['input_per_1m']
        cost_output = (output_tokens / 1_000_000) * model_pricing['output_per_1m']
        total_cost = cost_input + cost_output

        # Record cost
        now = datetime.now()
        timestamp = now.isoformat()
        date_key = now.strftime('%Y-%m-%d')
        hour_key = now.strftime('%Y-%m-%d-%H')

        # Update cost tracking
        if 'costs_by_date' not in self.cost_data:
            self.cost_data['costs_by_date'] = {}
        if 'costs_by_hour' not in self.cost_data:
            self.cost_data['costs_by_hour'] = {}

        self.cost_data['costs_by_date'][date_key] = \
            self.cost_data['costs_by_date'].get(date_key, 0.0) + total_cost
        self.cost_data['costs_by_hour'][hour_key] = \
            self.cost_data['costs_by_hour'].get(hour_key, 0.0) + total_cost

        # Save
        self._save_cost_data()

    def estimate_cost(
        self,
        content: str,
        model: str = "claude-sonnet-4-5"
    ) -> Dict:
        """
        Estimate cost before making API call.

        Args:
            content: Content to analyze
            model: Model to use

        Returns:
            Cost estimation dict
        """
        # Rough estimate: ~4 chars per token
        estimated_input_tokens = len(content) / 4
        estimated_output_tokens = min(estimated_input_tokens * 0.3, self.limits.max_tokens_per_request)

        # Get pricing
        pricing = {
            'claude-sonnet-4-5': {'input_per_1m': 3.00, 'output_per_1m': 15.00},
            'claude-haiku-3-5': {'input_per_1m': 0.80, 'output_per_1m': 4.00}
        }
        model_pricing = pricing.get(model, pricing['claude-sonnet-4-5'])

        cost_input = (estimated_input_tokens / 1_000_000) * model_pricing['input_per_1m']
        cost_output = (estimated_output_tokens / 1_000_000) * model_pricing['output_per_1m']
        estimated_cost = cost_input + cost_output

        # Get current usage
        usage = self._get_usage()

        return {
            'estimated_input_tokens': int(estimated_input_tokens),
            'estimated_output_tokens': int(estimated_output_tokens),
            'estimated_cost_usd': round(estimated_cost, 6),
            'remaining_budget_today': max(0, self.limits.max_cost_per_day_usd - usage['cost_today_usd']),
            'would_exceed_budget': (usage['cost_today_usd'] + estimated_cost) > self.limits.max_cost_per_day_usd
        }

    def get_cached_response(self, cache_key: str) -> Optional[Dict]:
        """
        Get cached AI response if available and fresh.

        Args:
            cache_key: Unique key for the content

        Returns:
            Cached response or None
        """
        cache_file = self.cache_dir / f"{cache_key}.json"

        if not cache_file.exists():
            return None

        try:
            with open(cache_file) as f:
                cached = json.load(f)

            # Check TTL
            cached_time = datetime.fromisoformat(cached['timestamp'])
            age_seconds = (datetime.now() - cached_time).total_seconds()

            if age_seconds > self.limits.cache_ttl_seconds:
                # Expired
                cache_file.unlink()
                return None

            return cached['response']

        except Exception:
            return None

    def cache_response(self, cache_key: str, response: Dict):
        """
        Cache AI response for future use.

        Args:
            cache_key: Unique key for the content
            response: Response to cache
        """
        cache_file = self.cache_dir / f"{cache_key}.json"

        try:
            cached = {
                'timestamp': datetime.now().isoformat(),
                'response': response
            }

            with open(cache_file, 'w') as f:
                json.dump(cached, f)

        except Exception:
            pass  # Cache failures shouldn't break the application

    def generate_cache_key(self, content: str, operation: str) -> str:
        """
        Generate cache key for content.

        Args:
            content: Content to cache
            operation: Operation type

        Returns:
            Cache key (hash)
        """
        key_input = f"{operation}:{content}"
        return hashlib.sha256(key_input.encode()).hexdigest()

    def _get_usage(self) -> Dict:
        """Get current usage statistics."""
        now = datetime.now()

        # Clean old data
        self._clean_old_data(now)

        # Count requests in time windows
        one_min_ago = now - timedelta(minutes=1)
        one_hour_ago = now - timedelta(hours=1)
        today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)

        requests = self.rate_data.get('requests', [])
        request_times = [datetime.fromisoformat(ts) for ts in requests]

        requests_last_minute = sum(1 for ts in request_times if ts > one_min_ago)
        requests_last_hour = sum(1 for ts in request_times if ts > one_hour_ago)
        requests_today = sum(1 for ts in request_times if ts > today_start)

        # Get costs
        today_str = now.strftime('%Y-%m-%d')
        hour_str = now.strftime('%Y-%m-%d-%H')

        cost_today = self.cost_data.get('costs_by_date', {}).get(today_str, 0.0)
        cost_last_hour = self.cost_data.get('costs_by_hour', {}).get(hour_str, 0.0)

        return {
            'requests_last_minute': requests_last_minute,
            'requests_last_hour': requests_last_hour,
            'requests_today': requests_today,
            'cost_today_usd': cost_today,
            'cost_last_hour_usd': cost_last_hour
        }

    def _record_request(self, timestamp: datetime):
        """Record a request timestamp."""
        if 'requests' not in self.rate_data:
            self.rate_data['requests'] = []

        self.rate_data['requests'].append(timestamp.isoformat())
        self._save_rate_data()

    def _calculate_retry_time(self, usage: Dict, window: str) -> int:
        """Calculate retry time in seconds."""
        if window == 'minute':
            return 60
        elif window == 'hour':
            return 3600
        else:  # day
            return 86400

    def _clean_old_data(self, now: datetime):
        """Remove old data to prevent unbounded growth."""
        # Keep only last 24 hours of requests
        cutoff = now - timedelta(hours=24)
        if 'requests' in self.rate_data:
            self.rate_data['requests'] = [
                ts for ts in self.rate_data['requests']
                if datetime.fromisoformat(ts) > cutoff
            ]

        # Keep only last 7 days of costs
        cutoff_date = (now - timedelta(days=7)).strftime('%Y-%m-%d')
        if 'costs_by_date' in self.cost_data:
            self.cost_data['costs_by_date'] = {
                date: cost for date, cost in self.cost_data['costs_by_date'].items()
                if date >= cutoff_date
            }

        # Keep only last 48 hours of hourly costs
        cutoff_hour = (now - timedelta(hours=48)).strftime('%Y-%m-%d-%H')
        if 'costs_by_hour' in self.cost_data:
            self.cost_data['costs_by_hour'] = {
                hour: cost for hour, cost in self.cost_data['costs_by_hour'].items()
                if hour >= cutoff_hour
            }

    def _load_rate_data(self) -> Dict:
        """Load rate limit data from file."""
        if self.rate_limit_file.exists():
            try:
                with open(self.rate_limit_file) as f:
                    return json.load(f)
            except Exception:
                pass
        return {'requests': []}

    def _save_rate_data(self):
        """Save rate limit data to file."""
        try:
            with open(self.rate_limit_file, 'w') as f:
                json.dump(self.rate_data, f)
        except Exception:
            pass

    def _load_cost_data(self) -> Dict:
        """Load cost tracking data from file."""
        if self.cost_tracking_file.exists():
            try:
                with open(self.cost_tracking_file) as f:
                    return json.load(f)
            except Exception:
                pass
        return {'costs_by_date': {}, 'costs_by_hour': {}}

    def _save_cost_data(self):
        """Save cost tracking data to file."""
        try:
            with open(self.cost_tracking_file, 'w') as f:
                json.dump(self.cost_data, f)
        except Exception:
            pass


# Global instance
_cost_controller = None


def get_cost_controller(limits: Optional[CostLimits] = None) -> CostController:
    """Get or create global cost controller instance."""
    global _cost_controller
    if _cost_controller is None:
        _cost_controller = CostController(limits)
    return _cost_controller
