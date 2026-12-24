import json
import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from gris.api import make_handler
from gris.store import WorkspaceStore


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        store = WorkspaceStore(Path(self.temp.name) / "workspace.json")
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(store))
        self.server.daemon_threads = True
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.base = f"http://127.0.0.1:{self.server.server_address[1]}"

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)
        self.temp.cleanup()

    def request(self, path, method="GET", payload=None):
        data = None if payload is None else json.dumps(payload).encode()
        request = Request(self.base + path, data=data, method=method, headers={"Content-Type": "application/json"} if data is not None else {})
        try:
            with urlopen(request, timeout=3) as response:
                body = response.read()
                return response.status, json.loads(body) if body else None, response.headers
        except HTTPError as error:
            body = error.read()
            return error.code, json.loads(body) if body else None, error.headers

    def test_health_and_security_headers(self):
        status, payload, headers = self.request("/api/health")
        self.assertEqual(status, 200)
        self.assertEqual(payload["status"], "ok")
        self.assertEqual(headers["X-Content-Type-Options"], "nosniff")
        self.assertIn("frame-ancestors 'none'", headers["Content-Security-Policy"])

    def test_create_location_and_relationship_then_path(self):
        _, a, _ = self.request("/api/locations", "POST", {"name": "Alpha", "latitude": 0, "longitude": 0})
        _, b, _ = self.request("/api/locations", "POST", {"name": "Beta", "latitude": 1, "longitude": 1})
        status, _, _ = self.request("/api/relationships", "POST", {"source_id": a["id"], "target_id": b["id"], "kind": "trade"})
        self.assertEqual(status, 201)
        status, path, _ = self.request(f"/api/path?from={a['id']}&to={b['id']}")
        self.assertEqual(status, 200)
        self.assertEqual(path["hops"], 1)

    def test_validation_error_is_json_400(self):
        status, payload, _ = self.request("/api/locations", "POST", {"name": "Bad", "latitude": 100, "longitude": 0})
        self.assertEqual(status, 400)
        self.assertIn("latitude", payload["error"])

    def test_demo_workspace_and_reset(self):
        status, payload, _ = self.request("/api/demo", "POST", {})
        self.assertEqual(status, 200)
        self.assertEqual(payload["location_count"], 5)
        status, payload, _ = self.request("/api/reset", "POST", {})
        self.assertEqual(status, 200)
        _, workspace, _ = self.request("/api/workspace")
        self.assertEqual(workspace["locations"], [])

    def test_static_application_is_served_with_csp(self):
        with urlopen(self.base + "/", timeout=3) as response:
            self.assertEqual(response.status, 200)
            self.assertIn(b"GRIS", response.read())
            self.assertIn("default-src 'self'", response.headers["Content-Security-Policy"])

    def test_update_location_and_missing_delete(self):
        _, location, _ = self.request("/api/locations", "POST", {"name": "Old", "latitude": 0, "longitude": 0})
        status, updated, _ = self.request(f"/api/locations/{location['id']}", "PUT", {"name": "New", "latitude": 1, "longitude": 2})
        self.assertEqual(status, 200)
        self.assertEqual(updated["name"], "New")
        status, payload, _ = self.request("/api/locations/missing", "DELETE")
        self.assertEqual(status, 404)
        self.assertIn("error", payload)

    def test_import_and_export_workspace(self):
        workspace = {"schema_version": 1, "locations": [{"id": "import-a", "name": "Import A", "latitude": 0, "longitude": 0}], "relationships": []}
        status, result, _ = self.request("/api/import", "POST", workspace)
        self.assertEqual(status, 200)
        self.assertEqual(result["location_count"], 1)
        status, exported, _ = self.request("/api/export")
        self.assertEqual(status, 200)
        self.assertEqual(exported["locations"][0]["id"], "import-a")

    def test_bad_import_does_not_replace_workspace(self):
        _, location, _ = self.request("/api/locations", "POST", {"name": "Keep", "latitude": 0, "longitude": 0})
        invalid = {"schema_version": 1, "locations": [{"id": "bad", "name": "Bad", "latitude": 92, "longitude": 0}], "relationships": []}
        status, _, _ = self.request("/api/import", "POST", invalid)
        self.assertEqual(status, 400)
        _, workspace, _ = self.request("/api/workspace")
        self.assertEqual(workspace["locations"][0]["id"], location["id"])


if __name__ == "__main__":
    unittest.main()
