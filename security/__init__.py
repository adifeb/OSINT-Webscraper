"""
Security module for OSINT scraper
Implements defense-in-depth against AI-specific attacks
"""

from .input_sanitizer import InputSanitizer, sanitize
from .prompt_injection_detector import PromptInjectionDetector, detect
from .output_validator import OutputValidator
from .audit_logger import AuditLogger

__all__ = [
    'InputSanitizer',
    'sanitize',
    'PromptInjectionDetector',
    'detect',
    'OutputValidator',
    'AuditLogger'
]
