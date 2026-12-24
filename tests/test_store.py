import json
import tempfile
import unittest
from pathlib import Path

from gris.models import ValidationError
from gris.store import WorkspaceStore


class StoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.store = WorkspaceStore(Path(self.temp.name) / "workspace.json")

    def tearDown(self):
        self.temp.cleanup()

    def create_two(self):
        a = self.store.add_location({"name": "A", "latitude": 0, "longitude": 0})
        b = self.store.add_location({"name": "B", "latitude": 1, "longitude": 1})
        return a, b

    def test_add_update_and_persist(self):
        location = self.store.add_location({"name": "A", "latitude": 0, "longitude": 0})
        updated = self.store.update_location(location["id"], {"name": "Alpha", "latitude": 2, "longitude": 3})
        self.assertEqual(updated["name"], "Alpha")
        reloaded = WorkspaceStore(self.store.path)
        self.assertEqual(reloaded.snapshot()["locations"][0]["name"], "Alpha")

    def test_delete_location_cascades_relationships(self):
        a, b = self.create_two()
        self.store.add_relationship({"source_id": a["id"], "target_id": b["id"]})
        self.assertTrue(self.store.delete_location(a["id"]))
        self.assertEqual(self.store.snapshot()["relationships"], [])

    def test_import_is_atomic_on_validation_error(self):
        location = self.store.add_location({"name": "Safe", "latitude": 0, "longitude": 0})
        with self.assertRaises(ValidationError):
            self.store.replace({"schema_version": 1, "locations": [{"id": "x", "name": "Bad", "latitude": 91, "longitude": 0}], "relationships": []})
        self.assertEqual(self.store.snapshot()["locations"][0]["id"], location["id"])

    def test_import_rejects_dangling_relationship(self):
        with self.assertRaises(ValidationError):
            self.store.replace({"schema_version": 1, "locations": [{"id": "a", "name": "A", "latitude": 0, "longitude": 0}], "relationships": [{"id": "r", "source_id": "a", "target_id": "missing"}]})

    def test_clear_writes_empty_workspace(self):
        self.store.add_location({"name": "A", "latitude": 0, "longitude": 0})
        self.store.clear()
        self.assertEqual(self.store.snapshot()["locations"], [])
        saved = json.loads(self.store.path.read_text())
        self.assertEqual(saved["schema_version"], 1)


if __name__ == "__main__":
    unittest.main()
