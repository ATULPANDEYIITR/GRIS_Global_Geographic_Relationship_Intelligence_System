"""Small, dependency-free HTTP API for the GRIS workspace."""
from __future__ import annotations

import json
import logging
import mimetypes
import os
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit
from typing import Any

from .analytics import haversine_km, insights, shortest_path
from .models import ValidationError
from .store import StoreError, WorkspaceStore

LOGGER = logging.getLogger("gris.http")
STATIC_DIR = Path(__file__).resolve().parent.parent / "static"
MAX_REQUEST_BYTES = 1_000_000

DEMO_LOCATIONS = [
    {"id": "demo-delhi", "name": "New Delhi", "kind": "city", "country": "India", "latitude": 28.6139, "longitude": 77.2090, "tags": ["demo", "hub"], "notes": "Illustrative sample record."},
    {"id": "demo-london", "name": "London", "kind": "city", "country": "United Kingdom", "latitude": 51.5072, "longitude": -0.1276, "tags": ["demo", "hub"], "notes": "Illustrative sample record."},
    {"id": "demo-singapore", "name": "Singapore", "kind": "port", "country": "Singapore", "latitude": 1.3521, "longitude": 103.8198, "tags": ["demo", "port"], "notes": "Illustrative sample record."},
    {"id": "demo-new-york", "name": "New York", "kind": "city", "country": "United States", "latitude": 40.7128, "longitude": -74.0060, "tags": ["demo", "hub"], "notes": "Illustrative sample record."},
    {"id": "demo-tokyo", "name": "Tokyo", "kind": "city", "country": "Japan", "latitude": 35.6762, "longitude": 139.6503, "tags": ["demo", "hub"], "notes": "Illustrative sample record."},
]
DEMO_RELATIONSHIPS = [
    {"id": "demo-rel-1", "source_id": "demo-delhi", "target_id": "demo-london", "kind": "collaboration", "strength": 4, "directed": False, "notes": "Illustrative only; not a statement about a real-world relationship."},
    {"id": "demo-rel-2", "source_id": "demo-london", "target_id": "demo-new-york", "kind": "transport", "strength": 3, "directed": False, "notes": "Illustrative only; not a statement about a real-world relationship."},
    {"id": "demo-rel-3", "source_id": "demo-singapore", "target_id": "demo-tokyo", "kind": "trade", "strength": 5, "directed": False, "notes": "Illustrative only; not a statement about a real-world relationship."},
    {"id": "demo-rel-4", "source_id": "demo-delhi", "target_id": "demo-singapore", "kind": "transport", "strength": 2, "directed": False, "notes": "Illustrative only; not a statement about a real-world relationship."},
]


def _json_bytes(payload: Any) -> bytes:
    return json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def make_handler(store: WorkspaceStore):
    class Handler(BaseHTTPRequestHandler):
        server_version = "GRIS/1.0"
        sys_version = ""

        def log_message(self, format_string: str, *args: Any) -> None:
            LOGGER.info("%s - %s", self.address_string(), format_string % args)

        def _send(self, status: int, body: bytes, content_type: str = "application/json; charset=utf-8") -> None:
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("Content-Security-Policy", "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; form-action 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            if body:
                self.wfile.write(body)

        def _json(self, status: int, payload: Any) -> None:
            self._send(status, _json_bytes(payload))

        def _body(self) -> dict[str, Any]:
            content_type = self.headers.get("Content-Type", "").split(";", 1)[0].strip().lower()
            if content_type != "application/json":
                raise ValidationError("Content-Type must be application/json")
            raw_length = self.headers.get("Content-Length", "")
            try:
                length = int(raw_length)
            except ValueError as exc:
                raise ValidationError("a valid Content-Length header is required") from exc
            if length < 0 or length > MAX_REQUEST_BYTES:
                raise ValidationError("request body exceeds the 1 MB limit")
            try:
                body = json.loads(self.rfile.read(length).decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                raise ValidationError("request body must be valid UTF-8 JSON") from exc
            if not isinstance(body, dict):
                raise ValidationError("request body must be a JSON object")
            return body

        def _route(self) -> tuple[str, dict[str, list[str]]]:
            parsed = urlsplit(self.path)
            return unquote(parsed.path), parse_qs(parsed.query, keep_blank_values=True)

        def _handle_error(self, exc: Exception) -> None:
            if isinstance(exc, ValidationError):
                self._json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
            elif isinstance(exc, StoreError):
                LOGGER.exception("workspace storage failure")
                self._json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": "workspace storage is unavailable"})
            else:
                LOGGER.exception("unexpected request failure")
                self._json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": "internal server error"})

        def do_GET(self) -> None:  # noqa: N802
            path, query = self._route()
            try:
                if path == "/api/health":
                    self._json(200, {"status": "ok", "service": "gris", "schema_version": 1})
                elif path == "/api/workspace":
                    self._json(200, store.snapshot())
                elif path == "/api/locations":
                    self._json(200, store.snapshot()["locations"])
                elif path == "/api/relationships":
                    self._json(200, store.snapshot()["relationships"])
                elif path in ("/api/summary", "/api/insights"):
                    data = store.snapshot()
                    result = insights(data["locations"], data["relationships"])
                    if path == "/api/summary":
                        result = {key: result[key] for key in ("location_count", "relationship_count", "connected_components", "average_degree", "network_density")}
                    self._json(200, result)
                elif path == "/api/path":
                    source_id = (query.get("from") or [""])[0]
                    target_id = (query.get("to") or [""])[0]
                    if not source_id or not target_id:
                        raise ValidationError("from and to query parameters are required")
                    data = store.snapshot()
                    path_ids = shortest_path(data["locations"], data["relationships"], source_id, target_id)
                    by_id = {item["id"]: item for item in data["locations"]}
                    self._json(200, {"path": path_ids, "locations": [by_id[item] for item in path_ids] if path_ids else [], "hops": len(path_ids) - 1 if path_ids else None})
                elif path == "/api/distance":
                    try:
                        coords = [float((query.get(key) or [""])[0]) for key in ("lat1", "lon1", "lat2", "lon2")]
                    except ValueError as exc:
                        raise ValidationError("all four coordinates must be numbers") from exc
                    if not (-90 <= coords[0] <= 90 and -90 <= coords[2] <= 90 and -180 <= coords[1] <= 180 and -180 <= coords[3] <= 180):
                        raise ValidationError("coordinates are outside valid latitude/longitude ranges")
                    self._json(200, {"distance_km": round(haversine_km(*coords), 2)})
                elif path == "/api/export":
                    self._send(200, _json_bytes(store.snapshot()), "application/json; charset=utf-8")
                elif path == "/" or path in ("/index.html", "/styles.css", "/app.js"):
                    filename = "index.html" if path == "/" else path.lstrip("/")
                    file_path = (STATIC_DIR / filename).resolve()
                    if file_path.parent != STATIC_DIR.resolve() or not file_path.is_file():
                        self._json(404, {"error": "not found"})
                        return
                    mime, _ = mimetypes.guess_type(str(file_path))
                    self._send(200, file_path.read_bytes(), f"{mime or 'application/octet-stream'}; charset=utf-8")
                else:
                    self._json(404, {"error": "not found"})
            except (ValidationError, StoreError) as exc:
                self._handle_error(exc)
            except Exception as exc:  # Defensive boundary for malformed requests and filesystem faults.
                self._handle_error(exc)

        def do_POST(self) -> None:  # noqa: N802
            path, _ = self._route()
            try:
                payload = self._body()
                if path == "/api/locations":
                    self._json(201, store.add_location(payload))
                elif path == "/api/relationships":
                    self._json(201, store.add_relationship(payload))
                elif path == "/api/import":
                    store.replace(payload)
                    self._json(200, {"status": "imported", "location_count": len(payload["locations"]), "relationship_count": len(payload["relationships"])})
                elif path == "/api/demo":
                    store.replace({"schema_version": 1, "locations": DEMO_LOCATIONS, "relationships": DEMO_RELATIONSHIPS})
                    self._json(200, {"status": "demo_loaded", "location_count": len(DEMO_LOCATIONS), "relationship_count": len(DEMO_RELATIONSHIPS)})
                elif path == "/api/reset":
                    store.clear()
                    self._json(200, {"status": "reset"})
                else:
                    self._json(404, {"error": "not found"})
            except Exception as exc:
                self._handle_error(exc)

        def do_PUT(self) -> None:  # noqa: N802
            path, _ = self._route()
            try:
                payload = self._body()
                parts = path.strip("/").split("/")
                if len(parts) == 3 and parts[:2] == ["api", "locations"]:
                    updated = store.update_location(parts[2], payload)
                    if updated is None:
                        self._json(404, {"error": "location not found"})
                    else:
                        self._json(200, updated)
                else:
                    self._json(404, {"error": "not found"})
            except Exception as exc:
                self._handle_error(exc)

        def do_DELETE(self) -> None:  # noqa: N802
            path, _ = self._route()
            parts = path.strip("/").split("/")
            try:
                if len(parts) == 3 and parts[:2] == ["api", "locations"]:
                    deleted = store.delete_location(parts[2])
                elif len(parts) == 3 and parts[:2] == ["api", "relationships"]:
                    deleted = store.delete_relationship(parts[2])
                else:
                    self._json(404, {"error": "not found"})
                    return
                if not deleted:
                    self._json(404, {"error": "record not found"})
                else:
                    self._json(200, {"status": "deleted"})
            except Exception as exc:
                self._handle_error(exc)

        def do_OPTIONS(self) -> None:  # noqa: N802
            self._json(405, {"error": "method not allowed"})

    return Handler


def serve(host: str = "127.0.0.1", port: int = 8765, data_file: str | Path = "data/workspace.json") -> None:
    if not 0 <= port <= 65535:
        raise ValueError("port must be between 0 and 65535")
    store = WorkspaceStore(data_file)
    server = ThreadingHTTPServer((host, port), make_handler(store))
    server.daemon_threads = True
    LOGGER.info("GRIS is running at http://%s:%d", host, server.server_address[1])
    try:
        server.serve_forever(poll_interval=0.25)
    except KeyboardInterrupt:
        LOGGER.info("Shutting down GRIS")
    finally:
        server.server_close()


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser(description="Run the GRIS geographic relationship workspace")
    parser.add_argument("--host", default=os.getenv("GRIS_HOST", "127.0.0.1"), help="bind address (default: loopback only)")
    parser.add_argument("--port", type=int, default=int(os.getenv("GRIS_PORT", "8765")), help="HTTP port")
    parser.add_argument("--data", default=os.getenv("GRIS_DATA_FILE", "data/workspace.json"), help="workspace JSON file")
    args = parser.parse_args()
    logging.basicConfig(level=os.getenv("GRIS_LOG_LEVEL", "INFO").upper(), format="%(asctime)s %(levelname)s %(message)s")
    serve(args.host, args.port, args.data)
