import unittest

from gris.models import ValidationError, make_location, make_relationship


class ModelTests(unittest.TestCase):
    def test_location_normalizes_and_validates(self):
        location = make_location({"name": "  Delhi ", "latitude": "28.6", "longitude": 77.2, "tags": [" Hub ", "hub"]})
        self.assertEqual(location["name"], "Delhi")
        self.assertEqual(location["latitude"], 28.6)
        self.assertEqual(location["tags"], ["Hub"])

    def test_location_rejects_invalid_coordinates(self):
        with self.assertRaises(ValidationError):
            make_location({"name": "Invalid", "latitude": 91, "longitude": 0})

    def test_location_rejects_boolean_coordinate(self):
        with self.assertRaises(ValidationError):
            make_location({"name": "Invalid", "latitude": True, "longitude": 0})

    def test_relationship_requires_existing_distinct_endpoints(self):
        with self.assertRaises(ValidationError):
            make_relationship({"source_id": "x", "target_id": "x"}, {"x"})
        with self.assertRaises(ValidationError):
            make_relationship({"source_id": "x", "target_id": "y"}, {"x"})

    def test_relationship_strength_is_bounded_integer(self):
        with self.assertRaises(ValidationError):
            make_relationship({"source_id": "x", "target_id": "y", "strength": 6}, {"x", "y"})
        with self.assertRaises(ValidationError):
            make_relationship({"source_id": "x", "target_id": "y", "strength": True}, {"x", "y"})


if __name__ == "__main__":
    unittest.main()
