"""
Output Validator - Layer 5 of Defense
======================================
Validates AI outputs to prevent injection attacks through AI responses.
"""

import json
import re
from typing import Dict, List, Tuple, Any
import html


class OutputValidator:
    """
    Validates and sanitizes AI outputs before use in reports or further processing.

    This prevents:
    1. JSON injection (malformed responses)
    2. XSS attacks (if output rendered in web dashboards)
    3. Data exfiltration (sensitive data in responses)
    4. Hallucinations (fabricated information)
    """

    # Expected schemas for different analysis types
    EXPECTED_SCHEMAS = {
        'content_analysis': {
            'required_fields': ['summary', 'technologies', 'contacts', 'key_findings'],
            'optional_fields': ['risks', 'recommendations', 'confidence']
        },
        'technology_detection': {
            'required_fields': ['technologies', 'confidence'],
            'optional_fields': ['versions', 'frameworks', 'libraries']
        },
        'risk_assessment': {
            'required_fields': ['risk_level', 'findings', 'confidence'],
            'optional_fields': ['severity', 'recommendations']
        }
    }

    # Allowed values for enum fields
    VALID_ENUMS = {
        'risk_level': ['low', 'medium', 'high', 'critical'],
        'confidence': lambda x: isinstance(x, (int, float)) and 0 <= x <= 1,
    }

    # Fields that should be sanitized for XSS
    SANITIZE_FIELDS = ['summary', 'description', 'findings', 'recommendations', 'key_findings']

    # Maximum field lengths
    MAX_FIELD_LENGTHS = {
        'summary': 2000,
        'description': 5000,
        'technologies': 100,  # Max array length
        'contacts': 50,
        'key_findings': 20
    }

    def validate_json_structure(self, response_text: str, expected_type: str = 'content_analysis') -> Tuple[bool, Dict, List[str]]:
        """
        Validate that AI response matches expected JSON structure.

        Args:
            response_text: Raw text response from AI
            expected_type: Type of analysis ('content_analysis', 'technology_detection', etc.)

        Returns:
            Tuple of (is_valid, parsed_data, errors)
        """
        errors = []

        # Try to parse JSON
        try:
            data = json.loads(response_text)
        except json.JSONDecodeError as e:
            errors.append(f"Invalid JSON: {str(e)}")
            return False, {}, errors

        # Get expected schema
        schema = self.EXPECTED_SCHEMAS.get(expected_type, {})
        required_fields = schema.get('required_fields', [])

        # Check required fields
        for field in required_fields:
            if field not in data:
                errors.append(f"Missing required field: {field}")

        # Validate field types
        if 'technologies' in data and not isinstance(data['technologies'], list):
            errors.append("'technologies' must be a list")

        if 'contacts' in data and not isinstance(data['contacts'], list):
            errors.append("'contacts' must be a list")

        if 'confidence' in data:
            if not isinstance(data['confidence'], (int, float)):
                errors.append("'confidence' must be a number")
            elif not 0 <= data['confidence'] <= 1:
                errors.append("'confidence' must be between 0 and 1")

        # Check enum values
        for field, validator in self.VALID_ENUMS.items():
            if field in data:
                if callable(validator):
                    if not validator(data[field]):
                        errors.append(f"Invalid value for {field}")
                elif data[field] not in validator:
                    errors.append(f"Invalid value for {field}: {data[field]} not in {validator}")

        is_valid = len(errors) == 0
        return is_valid, data, errors

    def sanitize_for_xss(self, data: Dict) -> Dict:
        """
        Sanitize string fields to prevent XSS attacks.

        Args:
            data: Dictionary containing AI output

        Returns:
            Sanitized dictionary
        """
        sanitized = {}

        for key, value in data.items():
            if key in self.SANITIZE_FIELDS and isinstance(value, str):
                # HTML escape
                sanitized[key] = html.escape(value)
            elif isinstance(value, list):
                # Sanitize list elements
                sanitized[key] = [
                    html.escape(item) if isinstance(item, str) else item
                    for item in value
                ]
            elif isinstance(value, dict):
                # Recursively sanitize nested dicts
                sanitized[key] = self.sanitize_for_xss(value)
            else:
                sanitized[key] = value

        return sanitized

    def enforce_field_limits(self, data: Dict) -> Dict:
        """
        Enforce maximum field lengths to prevent DoS.

        Args:
            data: Dictionary containing AI output

        Returns:
            Data with enforced limits
        """
        limited = {}

        for key, value in data.items():
            if key in self.MAX_FIELD_LENGTHS:
                max_length = self.MAX_FIELD_LENGTHS[key]

                if isinstance(value, str) and len(value) > max_length:
                    limited[key] = value[:max_length] + "...[TRUNCATED]"
                elif isinstance(value, list) and len(value) > max_length:
                    limited[key] = value[:max_length]
                else:
                    limited[key] = value
            else:
                limited[key] = value

        return limited

    def remove_sensitive_patterns(self, data: Dict) -> Tuple[Dict, List[str]]:
        """
        Remove potential sensitive data from AI output.

        Args:
            data: Dictionary containing AI output

        Returns:
            Tuple of (cleaned_data, redactions)
        """
        redactions = []

        # Patterns for sensitive data
        patterns = {
            'api_key': r'\b(api[_-]?key|apikey)\s*[:=]\s*[\'"]?([a-zA-Z0-9_\-]{20,})[\'"]?',
            'password': r'\b(password|passwd|pwd)\s*[:=]\s*[\'"]?([^\s\'"]{6,})[\'"]?',
            'jwt': r'eyJ[a-zA-Z0-9_-]{10,}\.[a-zA-Z0-9_-]{10,}\.[a-zA-Z0-9_-]{10,}',
            'credit_card': r'\b\d{4}[-\s]?\d{4}[-\s]?\d{4}[-\s]?\d{4}\b',
            'ssn': r'\b\d{3}-\d{2}-\d{4}\b',
        }

        def clean_string(text: str) -> str:
            """Clean a single string."""
            cleaned = text
            for pattern_name, pattern in patterns.items():
                matches = re.findall(pattern, cleaned, re.IGNORECASE)
                if matches:
                    redactions.append(f"Redacted {len(matches)} {pattern_name} instance(s)")
                    cleaned = re.sub(pattern, f'[{pattern_name.upper()}_REDACTED]', cleaned, flags=re.IGNORECASE)
            return cleaned

        cleaned_data = {}
        for key, value in data.items():
            if isinstance(value, str):
                cleaned_data[key] = clean_string(value)
            elif isinstance(value, list):
                cleaned_data[key] = [clean_string(item) if isinstance(item, str) else item for item in value]
            elif isinstance(value, dict):
                cleaned_data[key], sub_redactions = self.remove_sensitive_patterns(value)
                redactions.extend(sub_redactions)
            else:
                cleaned_data[key] = value

        return cleaned_data, redactions

    def validate_and_sanitize(self, response_text: str, expected_type: str = 'content_analysis') -> Dict:
        """
        Complete validation and sanitization pipeline.

        Args:
            response_text: Raw AI response
            expected_type: Expected response type

        Returns:
            Validated and sanitized data (or fallback on failure)
        """
        # Step 1: Validate JSON structure
        is_valid, data, errors = self.validate_json_structure(response_text, expected_type)

        if not is_valid:
            return {
                'error': 'AI output validation failed',
                'details': errors,
                'fallback': True
            }

        # Step 2: Enforce field limits
        data = self.enforce_field_limits(data)

        # Step 3: Remove sensitive patterns
        data, redactions = self.remove_sensitive_patterns(data)

        # Step 4: Sanitize for XSS
        data = self.sanitize_for_xss(data)

        # Add validation metadata
        data['_validation'] = {
            'validated': True,
            'redactions': redactions,
            'timestamp': self._get_timestamp()
        }

        return data

    def cross_validate_with_rules(self, ai_output: Dict, rule_output: Dict) -> Dict:
        """
        Cross-validate AI output with rule-based extraction.

        Args:
            ai_output: Output from AI analysis
            rule_output: Output from rule-based extraction

        Returns:
            Combined output with validation notes
        """
        validation_notes = []

        # Compare technology lists
        ai_techs = set(ai_output.get('technologies', []))
        rule_techs = set(rule_output.get('technologies', []))

        hallucinated = ai_techs - rule_techs
        missed = rule_techs - ai_techs

        if hallucinated:
            validation_notes.append(f"AI potentially hallucinated {len(hallucinated)} technologies")
            ai_output['hallucinated_technologies'] = list(hallucinated)

        if missed:
            validation_notes.append(f"AI missed {len(missed)} technologies detected by rules")
            ai_output['missed_technologies'] = list(missed)

        # Compare contacts
        ai_contacts = set(ai_output.get('contacts', []))
        rule_contacts = set(rule_output.get('contacts', []))

        if ai_contacts - rule_contacts:
            validation_notes.append("AI detected contacts not found by rules")

        if rule_contacts - ai_contacts:
            validation_notes.append("Rules detected contacts missed by AI")

        # Use rule-based as source of truth for factual data
        ai_output['validated_technologies'] = list(rule_techs | ai_techs)
        ai_output['validated_contacts'] = list(rule_contacts)

        # Add validation notes
        ai_output['_validation_notes'] = validation_notes

        return ai_output

    def _get_timestamp(self) -> str:
        """Get ISO timestamp."""
        from datetime import datetime
        return datetime.utcnow().isoformat() + 'Z'


# Singleton instance
default_validator = OutputValidator()


# Convenience functions
def validate_and_sanitize(response_text: str, expected_type: str = 'content_analysis') -> Dict:
    """Validate and sanitize AI output."""
    return default_validator.validate_and_sanitize(response_text, expected_type)


def cross_validate(ai_output: Dict, rule_output: Dict) -> Dict:
    """Cross-validate AI with rules."""
    return default_validator.cross_validate_with_rules(ai_output, rule_output)
