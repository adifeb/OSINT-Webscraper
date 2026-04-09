"""
Audit Logger - Security Event Logging
======================================
Comprehensive audit logging for compliance and security monitoring.
"""

import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional


class AuditLogger:
    """
    Comprehensive audit logger for security events and AI interactions.

    Logs:
    - All AI API calls with inputs/outputs
    - Security events (injection attempts, validation failures)
    - Cost tracking
    - User actions
    - Errors and exceptions
    """

    def __init__(self, log_dir: str = "logs", log_level: int = logging.INFO):
        """
        Initialize audit logger.

        Args:
            log_dir: Directory for log files
            log_level: Minimum log level
        """
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(parents=True, exist_ok=True)

        # Create separate loggers for different event types
        self.security_logger = self._setup_logger('security', 'security_events.log')
        self.ai_logger = self._setup_logger('ai_interactions', 'ai_interactions.log')
        self.cost_logger = self._setup_logger('costs', 'cost_tracking.log')
        self.audit_logger = self._setup_logger('audit', 'audit_trail.log')

    def _setup_logger(self, name: str, filename: str) -> logging.Logger:
        """Setup a logger with file handler."""
        logger = logging.getLogger(f'osint_scraper.{name}')
        logger.setLevel(logging.DEBUG)

        # File handler
        fh = logging.FileHandler(self.log_dir / filename)
        fh.setLevel(logging.DEBUG)

        # JSON formatter for structured logs
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        fh.setFormatter(formatter)

        logger.addHandler(fh)

        return logger

    def log_security_event(
        self,
        event_type: str,
        severity: str,
        details: Dict[str, Any],
        source: Optional[str] = None
    ):
        """
        Log a security event.

        Args:
            event_type: Type of security event (injection_attempt, validation_failure, etc.)
            severity: Severity level (low, medium, high, critical)
            details: Event details
            source: Source URL or identifier
        """
        event = {
            'timestamp': self._get_timestamp(),
            'event_type': event_type,
            'severity': severity,
            'source': source,
            'details': details
        }

        log_method = {
            'low': self.security_logger.info,
            'medium': self.security_logger.warning,
            'high': self.security_logger.error,
            'critical': self.security_logger.critical
        }.get(severity, self.security_logger.warning)

        log_method(json.dumps(event))

    def log_ai_interaction(
        self,
        operation: str,
        model: str,
        input_tokens: int,
        output_tokens: int,
        cost_usd: float,
        duration_ms: float,
        success: bool,
        metadata: Optional[Dict] = None
    ):
        """
        Log an AI API interaction.

        Args:
            operation: Type of operation (content_analysis, technology_detection, etc.)
            model: AI model used
            input_tokens: Number of input tokens
            output_tokens: Number of output tokens
            cost_usd: Estimated cost in USD
            duration_ms: API call duration in milliseconds
            success: Whether the call succeeded
            metadata: Additional metadata
        """
        interaction = {
            'timestamp': self._get_timestamp(),
            'operation': operation,
            'model': model,
            'tokens': {
                'input': input_tokens,
                'output': output_tokens,
                'total': input_tokens + output_tokens
            },
            'cost_usd': round(cost_usd, 6),
            'duration_ms': round(duration_ms, 2),
            'success': success,
            'metadata': metadata or {}
        }

        self.ai_logger.info(json.dumps(interaction))

        # Also log to cost tracker
        self.log_cost(cost_usd, operation, model)

    def log_cost(self, cost_usd: float, operation: str, model: str):
        """
        Log cost for tracking and budgeting.

        Args:
            cost_usd: Cost in USD
            operation: Operation type
            model: Model used
        """
        cost_entry = {
            'timestamp': self._get_timestamp(),
            'date': datetime.utcnow().strftime('%Y-%m-%d'),
            'cost_usd': round(cost_usd, 6),
            'operation': operation,
            'model': model
        }

        self.cost_logger.info(json.dumps(cost_entry))

    def log_injection_attempt(
        self,
        source: str,
        risk_score: float,
        indicators: Dict[str, Any],
        blocked: bool
    ):
        """
        Log a prompt injection attempt.

        Args:
            source: Source URL or content
            risk_score: Risk score (0-100)
            indicators: Detection indicators
            blocked: Whether the attempt was blocked
        """
        self.log_security_event(
            event_type='prompt_injection_attempt',
            severity='high' if risk_score > 75 else 'medium',
            details={
                'risk_score': risk_score,
                'indicators': indicators,
                'blocked': blocked
            },
            source=source
        )

    def log_validation_failure(
        self,
        operation: str,
        errors: list,
        ai_output: str,
        fallback_used: bool
    ):
        """
        Log an AI output validation failure.

        Args:
            operation: Operation that failed validation
            errors: List of validation errors
            ai_output: Raw AI output (truncated)
            fallback_used: Whether fallback was used
        """
        self.log_security_event(
            event_type='validation_failure',
            severity='medium',
            details={
                'operation': operation,
                'errors': errors,
                'ai_output_preview': ai_output[:200] + '...' if len(ai_output) > 200 else ai_output,
                'fallback_used': fallback_used
            }
        )

    def log_scraping_session(
        self,
        target: str,
        sources: list,
        user: str,
        authorized: bool,
        start_time: datetime
    ):
        """
        Log the start of a scraping session.

        Args:
            target: Target URL or organization
            sources: List of data sources to scrape
            user: Username
            authorized: Whether authorization was confirmed
            start_time: Session start time
        """
        session = {
            'timestamp': start_time.isoformat(),
            'event': 'scraping_session_start',
            'target': target,
            'sources': sources,
            'user': user,
            'authorized': authorized
        }

        self.audit_logger.info(json.dumps(session))

    def log_scraping_complete(
        self,
        target: str,
        duration_seconds: float,
        urls_scraped: int,
        data_points_collected: int,
        ai_calls: int,
        total_cost_usd: float,
        errors: int
    ):
        """
        Log the completion of a scraping session.

        Args:
            target: Target that was scraped
            duration_seconds: Total duration
            urls_scraped: Number of URLs scraped
            data_points_collected: Total data points
            ai_calls: Number of AI API calls
            total_cost_usd: Total cost
            errors: Number of errors
        """
        completion = {
            'timestamp': self._get_timestamp(),
            'event': 'scraping_session_complete',
            'target': target,
            'duration_seconds': round(duration_seconds, 2),
            'statistics': {
                'urls_scraped': urls_scraped,
                'data_points_collected': data_points_collected,
                'ai_calls': ai_calls,
                'total_cost_usd': round(total_cost_usd, 4),
                'errors': errors
            }
        }

        self.audit_logger.info(json.dumps(completion))

    def log_error(
        self,
        error_type: str,
        error_message: str,
        context: Optional[Dict] = None
    ):
        """
        Log an error event.

        Args:
            error_type: Type of error
            error_message: Error message
            context: Additional context
        """
        error_event = {
            'timestamp': self._get_timestamp(),
            'event': 'error',
            'error_type': error_type,
            'error_message': error_message,
            'context': context or {}
        }

        self.audit_logger.error(json.dumps(error_event))

    def get_session_summary(self, target: str) -> Dict[str, Any]:
        """
        Get summary statistics for a scraping session.

        Args:
            target: Target to get summary for

        Returns:
            Summary statistics
        """
        # In a production system, this would query the log files or a database
        # For now, return a placeholder
        return {
            'target': target,
            'note': 'Session summary would be generated from log files'
        }

    def _get_timestamp(self) -> str:
        """Get ISO timestamp."""
        return datetime.utcnow().isoformat() + 'Z'


# Global audit logger instance
_audit_logger = None


def get_audit_logger(log_dir: str = "logs") -> AuditLogger:
    """Get or create global audit logger instance."""
    global _audit_logger
    if _audit_logger is None:
        _audit_logger = AuditLogger(log_dir)
    return _audit_logger
