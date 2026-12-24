"""Thread-safe JSON persistence with atomic replacement."""
from __future__ import annotations

import json
import os
import tempfile
import threading
from pathlib import Path
from typing import Any

from .models import MAX_LOCATIONS, MAX_RELATIONSHIPS, ValidationError, make_location, make_relationship

SCHEMA_VERSION = 1
MAX_STORE_BYTES = 10 * 1024 * 1024


class StoreError(RuntimeError):
    """Raised when persisted workspace data cannot be read or written."""


class WorkspaceStore:
    def __init__(self, path: str | Path):
        self.path = Path(path).expanduser().resolve()
        self._lock = threading.RLock()
        self._locations: dict[str, dict[str, Any]] = {}
        self._relationships: dict[str, dict[str, Any]] = {}
        self._load()

    def _load(self) -> None:
        if not self.path.exists():
            return
        try:
            if self.path.stat().st_size > MAX_STORE_BYTES:
                raise StoreError("workspace file exceeds the 10 MB safety limit")
            payload = json.loads(self.path.read_text(encoding="utf-8"))
            if not isinstance(payload, dict) or payload.get("schema_version") != SCHEMA_VERSION:
                raise StoreError("unsupported or invalid workspace schema")
            locations = payload.get("locations", [])
            relationships = payload.get("relationships", [])
            if not isinstance(locations, list) or not isinstance(relationships, list):
                raise StoreError("workspace locations and relationships must be lists")
            self._replace_memory(locations, relationships)
        except (OSError, json.JSONDecodeError, ValidationError) as exc:
            raise StoreError(f"cannot load workspace file: {exc}") from exc

    def _replace_memory(self, locations: list[dict[str, Any]], relationships: list[dict[str, Any]]) -> None:
        if len(locations) > MAX_LOCATIONS or len(relationships) > MAX_RELATIONSHIPS:
            raise ValidationError("workspace exceeds the supported record limits")
        clean_locations: dict[str, dict[str, Any]] = {}
        for raw in locations:
            if not isinstance(raw, dict):
                raise ValidationError("each location must be an object")
            identifier = raw.get("id")
            if not isinstance(identifier, str) or not identifier or len(identifier) > 64 or identifier in clean_locations:
                raise ValidationError("each location must have a unique non-empty id")
            clean_locations[identifier] = make_location(raw, existing_id=identifier, created_at=raw.get("created_at"))
        clean_relationships: dict[str, dict[str, Any]] = {}
        for raw in relationships:
            if not isinstance(raw, dict):
                raise ValidationError("each relationship must be an object")
            identifier = raw.get("id")
            if not isinstance(identifier, str) or not identifier or len(identifier) > 64 or identifier in clean_relationships:
                raise ValidationError("each relationship must have a unique non-empty id")
            clean_relationships[identifier] = make_relationship(raw, set(clean_locations), existing_id=identifier, created_at=raw.get("created_at"))
        self._locations = clean_locations
        self._relationships = clean_relationships

    def _persist(self) -> None:
        payload = {"schema_version": SCHEMA_VERSION, "locations": list(self._locations.values()), "relationships": list(self._relationships.values())}
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = None
        try:
            with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=self.path.parent, delete=False) as handle:
                temporary = handle.name
                json.dump(payload, handle, ensure_ascii=False, indent=2)
                handle.write("\n")
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temporary, self.path)
        except OSError as exc:
            if temporary:
                try:
                    os.unlink(temporary)
                except OSError:
                    pass
            raise StoreError(f"cannot persist workspace: {exc}") from exc

    def snapshot(self) -> dict[str, Any]:
        with self._lock:
            return {"schema_version": SCHEMA_VERSION, "locations": list(self._locations.values()), "relationships": list(self._relationships.values())}

    def add_location(self, payload: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            if len(self._locations) >= MAX_LOCATIONS:
                raise ValidationError(f"a workspace can contain at most {MAX_LOCATIONS} locations")
            location = make_location(payload)
            self._locations[location["id"]] = location
            try:
                self._persist()
            except StoreError:
                del self._locations[location["id"]]
                raise
            return location

    def update_location(self, identifier: str, payload: dict[str, Any]) -> dict[str, Any] | None:
        with self._lock:
            current = self._locations.get(identifier)
            if current is None:
                return None
            updated = make_location(payload, existing_id=identifier, created_at=current["created_at"])
            self._locations[identifier] = updated
            try:
                self._persist()
            except StoreError:
                self._locations[identifier] = current
                raise
            return updated

    def delete_location(self, identifier: str) -> bool:
        with self._lock:
            current = self._locations.pop(identifier, None)
            if current is None:
                return False
            removed = {key: value for key, value in self._relationships.items() if identifier in (value["source_id"], value["target_id"])}
            for key in removed:
                del self._relationships[key]
            try:
                self._persist()
            except StoreError:
                self._locations[identifier] = current
                self._relationships.update(removed)
                raise
            return True

    def add_relationship(self, payload: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            if len(self._relationships) >= MAX_RELATIONSHIPS:
                raise ValidationError(f"a workspace can contain at most {MAX_RELATIONSHIPS} relationships")
            relationship = make_relationship(payload, set(self._locations))
            self._relationships[relationship["id"]] = relationship
            try:
                self._persist()
            except StoreError:
                del self._relationships[relationship["id"]]
                raise
            return relationship

    def delete_relationship(self, identifier: str) -> bool:
        with self._lock:
            current = self._relationships.pop(identifier, None)
            if current is None:
                return False
            try:
                self._persist()
            except StoreError:
                self._relationships[identifier] = current
                raise
            return True

    def replace(self, payload: dict[str, Any]) -> None:
        if not isinstance(payload, dict) or payload.get("schema_version") != SCHEMA_VERSION:
            raise ValidationError("import must contain schema_version 1")
        locations, relationships = payload.get("locations"), payload.get("relationships")
        if not isinstance(locations, list) or not isinstance(relationships, list):
            raise ValidationError("import must contain locations and relationships lists")
        with self._lock:
            old_locations, old_relationships = self._locations, self._relationships
            self._replace_memory(locations, relationships)
            try:
                self._persist()
            except StoreError:
                self._locations, self._relationships = old_locations, old_relationships
                raise

    def clear(self) -> None:
        self.replace({"schema_version": SCHEMA_VERSION, "locations": [], "relationships": []})
