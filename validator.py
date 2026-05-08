from typing import Any, Dict, Tuple

REQUIRED_FIELDS = {"name", "email", "summary", "sentiment"}
VALID_SENTIMENTS  = {"positive", "negative", "neutral"}

def validate_response(data: Dict[str, Any]) -> Tuple[bool, str]:
    """
    Validates the structured output from Gemini.
    Returns (is_valid: bool, error_message: str)
    """
    # Check for extra/hallucinated fields
    extra_fields = set(data.keys()) - REQUIRED_FIELDS
    if extra_fields:
        return False, f"Hallucinated extra fields: {extra_fields}"

    # Check all required fields exist
    missing = REQUIRED_FIELDS - set(data.keys())
    if missing:
        return False, f"Missing required fields: {missing}"

    # name → string or null
    if data["name"] is not None and not isinstance(data["name"], str):
        return False, f"'name' must be string or null, got {type(data['name'])}"

    # email → string or null
    if data["email"] is not None and not isinstance(data["email"], str):
        return False, f"'email' must be string or null, got {type(data['email'])}"

    # summary → non-empty string
    if not isinstance(data["summary"], str) or len(data["summary"].strip()) == 0:
        return False, "'summary' must be a non-empty string"

    # sentiment → one of three values
    if data["sentiment"] not in VALID_SENTIMENTS:
        return False, f"'sentiment' must be one of {VALID_SENTIMENTS}, got '{data['sentiment']}'"

    return True, "OK"