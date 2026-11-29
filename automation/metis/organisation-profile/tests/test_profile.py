import importlib.util
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

import yaml

MODULE = Path(__file__).resolve().parents[1] / "profile.py"
spec = importlib.util.spec_from_file_location("organisation_profile", MODULE)
profile = importlib.util.module_from_spec(spec)
spec.loader.exec_module(profile)


class FakeAPI:
    def __init__(self, existing=None):
        self.existing = existing
        self.writes = []
        self.record = existing

    def __call__(self, path, body=None):
        if body is not None:
            self.writes.append((path, body))
            self.record = {**(self.record or {}), **body, "id": 42,
                           "slug": "test-foundation", "type": "organisation"}
            return {"holon": self.record}
        if path.startswith("/holons?"):
            return {"items": [self.existing] if self.existing else [], "has_more": False}
        if path == "/holons/42":
            return self.record
        if path.startswith("/people?"):
            return {"items": [{"id": 9, "name": "Alex Smith", "contact": {"linkedin": "https://www.linkedin.com/in/another-alex/"}}], "has_more": False}
        raise AssertionError(path)


class ProfileTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "review.md"

    def draft(self, **changes):
        meta = {"status": "ready", "name": "Test Foundation",
                "source": "https://example.org/", "website": "https://example.org/",
                "candidate_people": [{"name": "Alex Smith", "role": "Researcher",
                                      "source": "https://example.org/team"}]}
        meta.update(changes)
        text = ("---\n" + yaml.safe_dump(meta) + "---\n\n" + profile.START +
                "\nWe support **community learning**.\n\n## Join in\n\nVisit [our website](https://example.org/).\n" +
                profile.END + "\n\n## Private editorial notes\nNEVER PUBLISH THIS.\n")
        self.path.write_text(text, encoding="utf-8")
        return profile.load_draft(self.path)

    def test_prompt_creates_markdown_without_network_or_overwrite(self):
        text = profile.prompt("https://www.linkedin.com/company/example/", self.path)
        self.assertIn("Write a welcoming, publication-ready profile", text)
        self.assertIn("Show the completed Markdown file FIRST", text)
        self.assertIn(profile.START, self.path.read_text())
        with self.assertRaises(FileExistsError):
            profile.prompt("https://example.org/", self.path)
        with self.assertRaisesRegex(ValueError, "status: ready"):
            profile.load_draft(self.path)

    def test_only_public_markdown_is_converted_and_written(self):
        draft = self.draft()
        fake = FakeAPI()
        upload = Mock()
        result = profile.apply(draft, draft["sha256"], fake, upload, lambda _: None)
        self.assertEqual(result["org_id"], 42)
        self.assertEqual([p for p, _ in fake.writes], ["/holons"])
        html = fake.writes[0][1]["description"]
        self.assertIn("<strong>community learning</strong>", html)
        self.assertIn("<h2>Join in</h2>", html)
        self.assertNotIn("NEVER PUBLISH", html)
        self.assertNotIn("Alex Smith", html)
        upload.assert_not_called()

    def test_changed_review_hash_makes_no_requests(self):
        draft = self.draft()
        call = Mock()
        with self.assertRaisesRegex(ValueError, "changed since review"):
            profile.apply(draft, "old-hash", call, Mock(), Mock())
        call.assert_not_called()

    def test_existing_candidate_blocks_creation_without_explicit_id(self):
        draft = self.draft()
        fake = FakeAPI({"id": 42, "name": "Test Foundation", "links": {}, "type": "organisation"})
        with self.assertRaisesRegex(ValueError, "set org_id"):
            profile.apply(draft, draft["sha256"], fake, Mock(), Mock())
        self.assertEqual(fake.writes, [])

    def test_fuzzy_name_hit_does_not_block_creation(self):
        draft = self.draft(name="NION")
        fake = FakeAPI()
        unrelated = {"id": 498, "name": "Gaia Alliance", "links": {}, "type": "organisation"}
        base = fake.__call__

        def call(path, body=None):
            if body is None and path.startswith("/holons?") and "q=" in path:
                return {"items": [unrelated, {**unrelated, "id": 7, "name": "NION Berlin"}], "has_more": False}
            return base(path, body)
        self.assertEqual([m["id"] for m in profile.org_matches(draft, call)], [7])
        self.assertTrue(profile._same_name("NION", "nion"))
        self.assertFalse(profile._same_name("NION", "Communion"))

    def test_update_preserves_human_added_links(self):
        draft = self.draft(org_id=42)
        fake = FakeAPI({"id": 42, "name": "Test Foundation", "type": "organisation",
                        "links": {"instagram": "https://instagram.com/example/"}})
        profile.apply(draft, draft["sha256"], fake, Mock(), Mock())
        self.assertEqual(fake.writes[0][0], "/holons/42/update")
        self.assertEqual(fake.record["links"]["instagram"], "https://instagram.com/example/")

    def test_person_name_match_stays_candidate_without_membership_write(self):
        draft = self.draft()
        fake = FakeAPI()
        result = profile.inspect(draft, fake)
        self.assertEqual(result["people"][0]["existing_candidates"][0]["id"], 9)
        self.assertIn("names alone are not identity", result["people"][0]["decision"])
        self.assertEqual(fake.writes, [])

    def test_logo_upload_failure_preserves_saved_id_and_does_not_retry_create(self):
        image = Path(self.temp.name) / "logo.png"
        image.write_bytes(b"\x89PNG\r\n\x1a\nfixture")
        draft = self.draft(logo="logo.png")
        fake, progress = FakeAPI(), Mock()
        with self.assertRaises(OSError):
            profile.apply(draft, draft["sha256"], fake, Mock(side_effect=OSError()), progress)
        self.assertEqual(len(fake.writes), 1)
        self.assertEqual(progress.call_args.args[0]["saved_org_id"], 42)

    def test_invalid_logo_prevents_readiness(self):
        image = Path(self.temp.name) / "logo.png"
        image.write_text("not an image")
        with self.assertRaisesRegex(ValueError, "PNG, JPEG"):
            self.draft(logo="logo.png")

    def test_readback_detects_lost_profile_text(self):
        draft = self.draft()
        fake = FakeAPI()

        def changed(path, body=None):
            value = fake(path, body)
            if path == "/holons/42":
                return {**value, "description": "Truncated"}
            return value

        with self.assertRaisesRegex(ValueError, "text differs"):
            profile.apply(draft, draft["sha256"], changed, Mock(), Mock())
        self.assertEqual(len(fake.writes), 1)


if __name__ == "__main__":
    unittest.main()
