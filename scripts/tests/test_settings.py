import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS))
import settings


class SettingsTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.path = Path(self.dir.name) / "settings" / "my_preferences.md"

    def tearDown(self):
        self.dir.cleanup()

    def test_missing_file_means_not_set(self):
        self.assertIsNone(settings.get("Meeting link", self.path))

    def test_set_creates_file_and_get_matches_loosely(self):
        settings.set_value("meeting link", "http://x.test/room", self.path)
        self.assertEqual(settings.get("Meeting-Link", self.path), "http://x.test/room")
        self.assertTrue(self.path.read_text().startswith("# My preferences"))

    def test_value_with_colon_survives(self):
        settings.set_value("Meeting link", "https://x.test:8443/a?b=c", self.path)
        self.assertEqual(settings.get("meeting link", self.path), "https://x.test:8443/a?b=c")

    def test_set_replaces_and_keeps_other_lines(self):
        settings.set_value("Meeting link", "one", self.path)
        settings.set_value("Default meeting length", "60 minutes", self.path)
        settings.set_value("meeting LINK", "two", self.path)
        self.assertEqual(settings.get("Meeting link", self.path), "two")
        self.assertEqual(settings.get("Default meeting length", self.path), "60 minutes")
        self.assertEqual(len(settings.entries(self.path)), 2)

    def test_duplicates_collapse_and_hand_edits_are_kept(self):
        self.path.parent.mkdir(parents=True)
        self.path.write_text("# Mine\n\nA note I wrote.\n\n- Meeting link: a\n- meeting link: b\n")
        settings.set_value("Meeting link", "c", self.path)
        text = self.path.read_text()
        self.assertIn("A note I wrote.", text)
        self.assertEqual(text.count("eeting link"), 1)
        self.assertEqual(settings.get("Meeting link", self.path), "c")

    def test_empty_value_counts_as_not_set(self):
        self.path.parent.mkdir(parents=True)
        self.path.write_text("- Meeting link:\n")
        self.assertIsNone(settings.get("Meeting link", self.path))
        with self.assertRaises(ValueError):
            settings.set_value("Meeting link", " ", self.path)


if __name__ == "__main__":
    unittest.main()
