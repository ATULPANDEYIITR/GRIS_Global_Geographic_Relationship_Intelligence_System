"""Validated domain models for the GRIS workspace."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

LOCATION_KINDS = {"city", "country", "region", "site", "port", "airport", "other"}
RELATIONSHIP_KINDS = {"trade", "transport", "collaboration", "proximity", "shared-border", "custom"}
MAX_LOCATIONS = 2_000
MAX_RELATIONSHIPS = 10_000


class ValidationError(ValueError):
    """Raised when incoming domain data is invalid."""


def _text(value: Any, field: str, maximum: int, *, required: bool = False) -> str:
    if value is None:
        value = ""
    if not isinstance(value, str):
        raise ValidationError(f"{field} must be text")
    value = value.strip()
    if required and not value:
        raise ValidationError(f"{field} is required")
    if len(value) > maximum:
        raise ValidationError(f"{field} must be {maximum} characters or fewer")
    return value


def _coordinate(value: Any, field: str, lower: float, upper: float) -> float:
    if isinstance(value, bool):
        raise ValidationError(f"{field} must be a number")
    try:
        number = float(value)
    except (TypeError, ValueError) as exc:
        raise ValidationError(f"{field} must be a number") from exc
    if not lower <= number <= upper:
        raise ValidationError(f"{field} must be between {lower:g} and {upper:g}")
    return round(number, 6)


def _tags(value: Any) -> list[str]:
    if value is None:
        return []
    if not isinstance(value, list) or len(value) > 12:
        raise ValidationError("tags must be a list containing at most 12 items")
    tags: list[str] = []
    for item in value:
        tag = _text(item, "tag", 32, required=True)
        if tag and tag.casefold() not in {existing.casefold() for existing in tags}:
            tags.append(tag)
    return tags


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def make_location(payload: dict[str, Any], *, existing_id: str | None = None, created_at: str | None = None) -> dict[str, Any]:
    if not isinstance(payload, dict):
        raise ValidationError("location must be an object")
    kind = _text(payload.get("kind", "city"), "kind", 24, required=True).lower()
    if kind not in LOCATION_KINDS:
        raise ValidationError(f"kind must be one of: {', '.join(sorted(LOCATION_KINDS))}")
    return {
        "id": existing_id or str(uuid4()),
        "name": _text(payload.get("name"), "name", 120, required=True),
        "kind": kind,
        "country": _text(payload.get("country"), "country", 80),
        "latitude": _coordinate(payload.get("latitude"), "latitude", -90, 90),
        "longitude": _coordinate(payload.get("longitude"), "longitude", -180, 180),
        "tags": _tags(payload.get("tags", [])),
        "notes": _text(payload.get("notes"), "notes", 500),
        "created_at": created_at or utc_now(),
        "updated_at": utc_now(),
    }


def make_relationship(payload: dict[str, Any], location_ids: set[str], *, existing_id: str | None = None, created_at: str | None = None) -> dict[str, Any]:
    if not isinstance(payload, dict):
        raise ValidationError("relationship must be an object")
    source_id = _text(payload.get("source_id"), "source_id", 64, required=True)
    target_id = _text(payload.get("target_id"), "target_id", 64, required=True)
    if source_id == target_id:
        raise ValidationError("a location cannot have a relationship with itself")
    if source_id not in location_ids or target_id not in location_ids:
        raise ValidationError("both relationship endpoints must exist")
    kind = _text(payload.get("kind", "custom"), "kind", 32, required=True).lower()
    if kind not in RELATIONSHIP_KINDS:
        raise ValidationError(f"kind must be one of: {', '.join(sorted(RELATIONSHIP_KINDS))}")
    strength = payload.get("strength", 3)
    if isinstance(strength, bool) or not isinstance(strength, int) or not 1 <= strength <= 5:
        raise ValidationError("strength must be an integer from 1 to 5")
    directed = payload.get("directed", False)
    if not isinstance(directed, bool):
        raise ValidationError("directed must be true or false")
    return {
        "id": existing_id or str(uuid4()),
        "source_id": source_id,
        "target_id": target_id,
        "kind": kind,
        "strength": strength,
        "directed": directed,
        "notes": _text(payload.get("notes"), "notes", 500),
        "created_at": created_at or utc_now(),
        "updated_at": utc_now(),
    }
