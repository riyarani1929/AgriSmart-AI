"""Input validation, sanitization, and HTTP response helpers."""
import re
from typing import Any, Dict, List, Optional, Tuple
from flask import jsonify

EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
PHONE_RE = re.compile(r"^[0-9]{10}$")


def error_response(message: str, status_code: int = 400, details: Optional[Any] = None):
    """Build a consistent JSON error response."""
    payload: Dict[str, Any] = {"success": False, "error": message}
    if details is not None:
        payload["details"] = details
    return jsonify(payload), status_code


def success_response(data: Dict[str, Any], status_code: int = 200):
    """Build a consistent JSON success response."""
    payload = {"success": True, **data}
    return jsonify(payload), status_code


def validate_required_fields(
    data: Optional[Dict[str, Any]], required: List[str]
) -> Tuple[bool, Optional[str]]:
    """Verify all required fields are present and non-empty."""
    if not isinstance(data, dict):
        return False, "Request body must be valid JSON."
    missing = [f for f in required if data.get(f) is None or str(data.get(f)).strip() == ""]
    if missing:
        return False, f"Missing required fields: {', '.join(missing)}"
    return True, None


def validate_email(email: str) -> bool:
    return bool(EMAIL_RE.match(str(email).strip()))


def validate_phone(phone: str) -> bool:
    cleaned = re.sub(r"[\s+\-()]", "", str(phone))
    if cleaned.startswith("91") and len(cleaned) == 12:
        cleaned = cleaned[2:]
    return bool(PHONE_RE.match(cleaned))


def sanitize_text(value: Any, max_len: int = 500) -> str:
    if value is None:
        return ""
    return str(value).strip()[:max_len]


def allowed_image_file(filename: str, allowed_extensions: set) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in allowed_extensions
