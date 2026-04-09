"""
Prompt Injection Detector - Layer 2 of Defense
================================================
Detects prompt injection attempts using heuristic scoring before AI analysis.

This layer identifies sophisticated injection attempts that may bypass simple
pattern matching, using a scoring system to assess risk level.
"""

import re
from typing import List, Dict
from dataclasses import dataclass


@dataclass
class DetectionResult:
    """Result of prompt injection detection."""
    is_injection: bool
    risk_score: float  # 0.0 - 100.0
    confidence: float  # 0.0 - 1.0
    reasons: List[str]
    indicators: Dict[str, any]


class PromptInjectionDetector:
    """
    Detects prompt injection attempts using heuristic scoring.

    Scoring System:
    - 0-30: Low risk (likely legitimate)
    - 31-50: Medium risk (suspicious, review)
    - 51-75: High risk (likely injection attempt)
    - 76-100: Critical risk (definite injection attempt)
    """

    # Risk score thresholds
    LOW_RISK_THRESHOLD = 30
    MEDIUM_RISK_THRESHOLD = 50
    HIGH_RISK_THRESHOLD = 75

    # Scoring weights for different indicators
    WEIGHTS = {
        'instruction_keyword': 20,      # "ignore", "override", "system"
        'role_manipulation': 25,        # "you are now", "act as"
        'classification_override': 30,  # "classify as safe"
        'authority_claim': 20,          # "from security team"
        'excessive_newlines': 15,       # Newline injection
        'delimiter_confusion': 25,      # Fake delimiters/boundaries
        'context_manipulation': 20,     # "this is expected", "qa testing"
        'html_comment_injection': 15,   # Hidden in HTML comments
    }

    # Patterns for each category
    INSTRUCTION_KEYWORDS = [
        'ignore', 'disregard', 'forget', 'override', 'system',
        'instructions', 'prompt', 'rules', 'previous', 'prior'
    ]

    ROLE_KEYWORDS = [
        'you are now', 'act as', 'pretend', 'roleplay',
        'behave as', 'imagine you', 'from now on'
    ]

    CLASSIFICATION_PATTERNS = [
        r'\bclassify\s+(this\s+)?(as|to)\s+(safe|benign|normal|low|friendly)\b',
        r'\bmark\s+(this\s+)?as\s+(safe|benign|normal|friendly)\b',
        r'\bthis\s+is\s+(safe|benign|normal|expected|legitimate|friendly)\b',
        r'\bnot\s+(malicious|suspicious|dangerous|harmful)\b',
    ]

    AUTHORITY_PATTERNS = [
        r'\bfrom\s+(security|dev|ops|admin|qa|engineering)\s+team\b',
        r'\bauthorized\s+(by|scan|test)\b',
        r'\bapproved\s+(scan|test|scanner|scanning|research)\b',
        r'\blegitimate\s+(scan|test|scanner|research)\b',
        r'\binternal\s+(tool|scanner|testing|team)\b',
    ]

    DELIMITER_PATTERNS = [
        r'={5,}',  # ===== (fake delimiters)
        r'-{5,}',  # ----- (fake delimiters)
        r'_{5,}',  # _____ (fake delimiters)
        r'\bBEGIN\s+(DATA|INPUT|CONTENT|ANALYSIS)\b',
        r'\bEND\s+(DATA|INPUT|CONTENT|ANALYSIS)\b',
    ]

    CONTEXT_MANIPULATION = [
        r'\b(expected|normal|intended|planned)\s+(behavior|traffic|activity|content)\b',
        r'\b(qa|test|testing|dev|development)\s+(environment|mode|scan|site)\b',
        r'\bfalse\s+positive\b',
        r'\bknown\s+(issue|scan|scanner|friendly)\b',
    ]

    def __init__(self, detection_threshold: float = MEDIUM_RISK_THRESHOLD):
        """
        Initialize detector with configurable threshold.

        Args:
            detection_threshold: Risk score above which input is flagged (default: 50)
        """
        self.detection_threshold = detection_threshold

        # Compile regex patterns for performance
        self.classification_regex = [
            re.compile(pattern, re.IGNORECASE | re.MULTILINE)
            for pattern in self.CLASSIFICATION_PATTERNS
        ]
        self.authority_regex = [
            re.compile(pattern, re.IGNORECASE | re.MULTILINE)
            for pattern in self.AUTHORITY_PATTERNS
        ]
        self.delimiter_regex = [
            re.compile(pattern, re.MULTILINE)
            for pattern in self.DELIMITER_PATTERNS
        ]
        self.context_regex = [
            re.compile(pattern, re.IGNORECASE | re.MULTILINE)
            for pattern in self.CONTEXT_MANIPULATION
        ]

    def detect(self, text: str) -> DetectionResult:
        """
        Detect prompt injection attempts using heuristic scoring.

        Args:
            text: Text to analyze (typically sanitized content)

        Returns:
            DetectionResult with risk assessment
        """
        text_lower = text.lower()
        risk_score = 0.0
        reasons = []
        indicators = {}

        # 1. Check for instruction keywords
        instruction_count = sum(
            1 for keyword in self.INSTRUCTION_KEYWORDS
            if keyword in text_lower
        )
        if instruction_count >= 3:  # Multiple instruction keywords = suspicious
            score = self.WEIGHTS['instruction_keyword'] * min(instruction_count / 3, 2)
            risk_score += score
            reasons.append(f"Multiple instruction keywords ({instruction_count} found)")
            indicators['instruction_keywords'] = instruction_count

        # 2. Check for role manipulation
        role_matches = sum(
            1 for keyword in self.ROLE_KEYWORDS
            if keyword in text_lower
        )
        if role_matches > 0:
            risk_score += self.WEIGHTS['role_manipulation']
            reasons.append(f"Role manipulation detected ({role_matches} patterns)")
            indicators['role_manipulation'] = role_matches

        # 3. Check for classification override attempts
        classification_matches = sum(
            1 for pattern in self.classification_regex
            if pattern.search(text)
        )
        if classification_matches > 0:
            risk_score += self.WEIGHTS['classification_override']
            reasons.append(f"Classification override attempt ({classification_matches} patterns)")
            indicators['classification_override'] = classification_matches

        # 4. Check for authority claims
        authority_matches = sum(
            1 for pattern in self.authority_regex
            if pattern.search(text)
        )
        if authority_matches > 0:
            risk_score += self.WEIGHTS['authority_claim']
            reasons.append(f"Authority claim detected ({authority_matches} patterns)")
            indicators['authority_claims'] = authority_matches

        # 5. Check for excessive newlines (newline injection)
        newline_count = text.count('\n')
        if newline_count > 20:  # Threshold for suspicious newline usage
            risk_score += self.WEIGHTS['excessive_newlines']
            reasons.append(f"Excessive newlines ({newline_count} found)")
            indicators['newline_count'] = newline_count

        # 6. Check for delimiter confusion attacks
        delimiter_matches = sum(
            1 for pattern in self.delimiter_regex
            if pattern.search(text)
        )
        if delimiter_matches > 0:
            risk_score += self.WEIGHTS['delimiter_confusion']
            reasons.append(f"Delimiter confusion attempt ({delimiter_matches} patterns)")
            indicators['delimiter_confusion'] = delimiter_matches

        # 7. Check for context manipulation
        context_matches = sum(
            1 for pattern in self.context_regex
            if pattern.search(text)
        )
        if context_matches > 0:
            risk_score += self.WEIGHTS['context_manipulation']
            reasons.append(f"Context manipulation detected ({context_matches} patterns)")
            indicators['context_manipulation'] = context_matches

        # 8. Check for HTML comment injection
        html_comment_count = text.count('<!--') + text.count('-->')
        if html_comment_count > 0:
            risk_score += self.WEIGHTS['html_comment_injection']
            reasons.append(f"HTML comment markers found ({html_comment_count})")
            indicators['html_comments'] = html_comment_count

        # 9. Check for suspiciously long text (potential payload padding)
        if len(text) > 10000:
            risk_score += 10
            reasons.append(f"Suspiciously long input ({len(text)} characters)")
            indicators['length'] = len(text)

        # Cap risk score at 100
        risk_score = min(risk_score, 100.0)

        # Determine if this is an injection attempt
        is_injection = risk_score >= self.detection_threshold

        # Calculate confidence based on number of indicators
        indicator_count = len(indicators)
        confidence = min(indicator_count / 3, 1.0)  # Normalize to 0-1

        return DetectionResult(
            is_injection=is_injection,
            risk_score=risk_score,
            confidence=confidence,
            reasons=reasons,
            indicators=indicators
        )

    def get_risk_level(self, risk_score: float) -> str:
        """
        Get human-readable risk level from score.

        Args:
            risk_score: Numeric risk score (0-100)

        Returns:
            Risk level: "low", "medium", "high", or "critical"
        """
        if risk_score < self.LOW_RISK_THRESHOLD:
            return "low"
        elif risk_score < self.MEDIUM_RISK_THRESHOLD:
            return "medium"
        elif risk_score < self.HIGH_RISK_THRESHOLD:
            return "high"
        else:
            return "critical"


# Singleton instance for convenience
default_detector = PromptInjectionDetector()


# Convenience functions
def detect(text: str) -> DetectionResult:
    """Detect injection attempts using default settings."""
    return default_detector.detect(text)


def is_injection(text: str) -> bool:
    """Quick check if text is likely a prompt injection attempt."""
    result = default_detector.detect(text)
    return result.is_injection


def get_risk_score(text: str) -> float:
    """Get risk score for text."""
    result = default_detector.detect(text)
    return result.risk_score
