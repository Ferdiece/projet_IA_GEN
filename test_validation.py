import unittest
from taskboard.errors import ValidationError
from taskboard.validation import create_payload, update_payload, text_field

class ValidationTests(unittest.TestCase):
    def test_trim_title(self):
        self.assertEqual(create_payload({"title": "  A  "})["title"], "A")

    def test_title_max(self):
        with self.assertRaises(ValidationError):
            create_payload({"title": "x" * 121})

    def test_description_max(self):
        with self.assertRaises(ValidationError):
            create_payload({"title": "A", "description": "x" * 1001})

    def test_unknown_key(self):
        with self.assertRaises(ValidationError):
            create_payload({"title": "A", "due_date": "2027-01-01"})

    def test_invalid_priority(self):
        with self.assertRaises(ValidationError):
            create_payload({"title": "A", "priority": "urgent"})

    def test_create_status_not_allowed(self):
        with self.assertRaises(ValidationError):
            create_payload({"title": "A", "status": "done"})

    def test_patch_empty(self):
        with self.assertRaises(ValidationError):
            update_payload({})

    def test_patch_status_invalid(self):
        with self.assertRaises(ValidationError):
            update_payload({"status": "archived"})

    def test_nonstring(self):
        with self.assertRaises(ValidationError):
            text_field(123, "title", 120, True)
