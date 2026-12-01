import io
import sys
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import metis_ops

CFG = {"holder_id": 2324, "inbox_quest_id": 2325, "person_id": 52, "people_journey": "action-people"}


def http_error(code, body=b'{"code":"x","message":"bad"}'):
    return HTTPError("https://example/api", code, "err", {}, io.BytesIO(body))


def grouped(*items, truncated=False):
    return {"group": "calendar", "total": len(items), "truncated": truncated,
            "groups": [{"key": "k", "label": "L", "items": list(items)}]}


def outreach_page(*items, has_more=False):
    return {"items": list(items), "has_more": has_more, "limit": 200}


class FakeApi:
    """Records (path, body) and answers from a list of responses or exceptions."""

    def __init__(self, *responses):
        self.calls, self.responses = [], list(responses)

    def __call__(self, path, token=None, body=None, key=None):
        self.calls.append((path, body))
        r = self.responses.pop(0)
        if isinstance(r, Exception):
            raise r
        return r


class RichTextTests(unittest.TestCase):
    def test_lists_paragraphs_and_inline(self):
        html = metis_ops.rich_text("Goals\n- Who we need\n- **Requirements**:\n  - Sales\n  - Partners\n\nDone when [sent](https://x.io/a).")
        self.assertEqual(
            html,
            '<p>Goals</p><ul><li>Who we need</li><li><strong>Requirements</strong>:<ul><li>Sales</li>'
            '<li>Partners</li></ul></li></ul><p>Done when <a href="https://x.io/a">sent</a>.</p>')

    def test_html_with_blocks_is_kept(self):
        self.assertEqual(metis_ops.rich_text("<p>ok</p><ul><li>a</li></ul>"), "<p>ok</p><ul><li>a</li></ul>")

    def test_plain_line_becomes_a_paragraph_and_escapes(self):
        self.assertEqual(metis_ops.rich_text("a & b <c>"), "<p>a &amp; b &lt;c&gt;</p>")

    def test_empty(self):
        self.assertEqual(metis_ops.rich_text("  "), "")


class MetisOpsTests(unittest.TestCase):
    def test_snapshot_merges_and_flags_truncated(self):
        fake = FakeApi(
            grouped({"id": 1, "name": "a"}),
            grouped({"id": 1, "finished_at": None}, {"id": 2, "finished_at": "2026-11-30T10:00:00Z"}, truncated=True),
            outreach_page(),
        )
        with patch.object(metis_ops, "call", fake):
            snap = metis_ops.snapshot("t", CFG, date(2026, 11, 30))
        self.assertEqual([a["id"] for a in snap["open"]], [1])
        self.assertNotIn("focus_quest_ids", snap)
        self.assertEqual(snap["done_today_ids"], [2])
        self.assertFalse(snap["truncated"])
        self.assertFalse(snap["open_truncated"])
        self.assertTrue(snap["done_truncated"])
        self.assertIn("finished_since=2026-11-30", fake.calls[1][0])
        self.assertFalse(any("info_field" in c[0] for c in fake.calls))

    def test_snapshot_pages_outreach_and_counts_only_today_completions(self):
        row = {"id": 1, "action_type": "send_message", "target_person_name": "Ana",
               "status": "pending", "message_body": "private draft"}
        done = dict(row, id=2, status="done", completed_at="2026-11-30T12:00:00Z")
        earlier = dict(done, id=3, completed_at="2026-11-29T12:00:00Z")
        cancelled = dict(done, id=4, status="cancelled")
        fake = FakeApi(grouped({"id": 1}), grouped(), outreach_page(row, earlier, has_more=True),
                       outreach_page(done, cancelled, row))
        with patch.object(metis_ops, "call", fake):
            snap = metis_ops.snapshot("t", CFG, date(2026, 11, 30))
        self.assertEqual([a["id"] for a in snap["open"]], [1, "outreach:1"])
        self.assertNotIn("message_body", snap["open"][1])
        self.assertEqual(snap["done_today_ids"], ["outreach:2"])
        self.assertEqual(fake.calls[-1][0], "/outreach/actions?limit=200&offset=200")

    def test_snapshot_keeps_audax_when_outreach_access_is_unavailable(self):
        fake = FakeApi(grouped({"id": 1}), grouped(), http_error(403))
        with patch.object(metis_ops, "call", fake):
            snap = metis_ops.snapshot("t", CFG, date(2026, 11, 30))
        self.assertEqual([a["id"] for a in snap["open"]], [1])
        self.assertTrue(snap["outreach_error"])

    def test_week_snapshot_merges_quests_and_survives_holder_400(self):
        fake = FakeApi(
            grouped({"id": 1}),
            grouped({"id": 2, "finished_at": "2026-11-29T10:00:00Z"}, {"id": 3, "finished_at": "2026-11-28T10:00:00Z",
                                                                       "step_slug": "retired"}),
            http_error(400),
            {"items": [{"id": 40}, {"id": 41}]},
            outreach_page(),
        )
        focus = [{"quest_id": 41, "name": "Listed"}, {"quest_id": 60, "name": "Not listed"}]
        with patch.object(metis_ops, "call", fake):
            snap = metis_ops.week_snapshot("t", CFG, date(2026, 11, 23), focus_quests=focus)
        # A local focus quest METIS did not list is still reviewed.
        self.assertEqual([q["id"] for q in snap["quests"]], [40, 41, 60])
        self.assertEqual(snap["quests"][2]["name"], "Not listed")
        self.assertEqual([a["id"] for a in snap["done"]], [2])
        self.assertIn("finished_since=2026-11-23", fake.calls[1][0])
        self.assertEqual([c[0] for c in fake.calls[2:4]], ["/quests?held_by=2324", "/quests?filter=mine"])

    def test_week_snapshot_raises_other_quest_errors(self):
        fake = FakeApi(grouped(), grouped(), http_error(500))
        with patch.object(metis_ops, "call", fake), self.assertRaises(HTTPError):
            metis_ops.week_snapshot("t", CFG, date(2026, 11, 23))

    def test_snapshot_keeps_commitments_beyond_cap(self):
        page = grouped(*[{"id": i, "name": f"a{i}"} for i in range(100)], truncated=True)
        page["total"] = 140
        promise = {"id": 500, "name": "undated promise", "slug": "p",
                   "lifecycle": {"step_slug": "to-do", "finished": False}}
        kept = {"id": 501, "name": "kept promise", "lifecycle": {"step_slug": "done", "finished": True}}
        # 3 is already in the page, 500 is past the cap, 501 is finished, 502 was deleted.
        fake = FakeApi(page, promise, kept, http_error(404), grouped(), outreach_page())
        with patch.object(metis_ops, "call", fake):
            snap = metis_ops.snapshot("t", CFG, date(2026, 11, 30), commitment_ids=[3, 500, 501, 502])
        ids = [a["id"] for a in snap["open"]]
        self.assertEqual(len(ids), 101)
        self.assertIn(500, ids)
        self.assertNotIn(501, ids)
        self.assertTrue(snap["open_truncated"])
        self.assertEqual(snap["open_total"], 140)
        self.assertEqual([c[0] for c in fake.calls[1:4]], ["/holons/500", "/holons/501", "/holons/502"])

    def test_snapshot_retired_is_not_a_win(self):
        fake = FakeApi(grouped(),
                       grouped({"id": 2, "step_slug": "done", "finished_at": "2026-11-30T10:00:00Z"},
                               {"id": 3, "step_slug": "retired", "finished_at": "2026-11-30T11:00:00Z"}),
                       outreach_page())
        with patch.object(metis_ops, "call", fake):
            snap = metis_ops.snapshot("t", CFG, date(2026, 11, 30))
        self.assertEqual(snap["done_today_ids"], [2])

    def test_capture_full_sequence(self):
        fake = FakeApi(grouped(), {"id": 77, "slug": "mark-venue"}, {}, {"created": 1, "errors": 0, "items": []}, {})
        spec = {"name": "Mark: venue budget", "commitment": True, "source_link": "https://mail/1",
                "people": [{"person_id": 9, "step": "waiting-on-them"}], "due": "2026-12-04", "waiting": True}
        with patch.object(metis_ops, "call", fake):
            out = metis_ops.capture("t", CFG, spec)
        self.assertEqual(out, {"status": "created", "action_id": 77, "url": "https://app.the-gathering.earth/mark-venue/about/"})
        paths = [c[0] for c in fake.calls[1:]]
        self.assertIn("source_link", fake.calls[0][0])
        self.assertEqual(paths, ["/actions", "/holons/77/update", "/holons/77/memberships:bulk-add",
                                 "/holons/77/lifecycle/update"])
        self.assertEqual(fake.calls[1][1]["parent_id"], 2325)
        # The commitment is the user's own marker: it never reaches METIS.
        self.assertEqual(fake.calls[2][1], {"info_fields": {"source_link": "https://mail/1"}})
        self.assertEqual(fake.calls[3][1], {"journey": "action-people",
                                            "items": [{"person_id": 9, "step_slug": "waiting-on-them"}]})
        life = fake.calls[4][1]
        self.assertEqual(life["step_slug"], "waiting")
        self.assertEqual(life["follow_up_after"], "2026-12-04")
        self.assertTrue(life["note"])

    def test_capture_minimal_makes_one_call(self):
        fake = FakeApi({"id": 5, "slug": "x"})
        with patch.object(metis_ops, "call", fake):
            out = metis_ops.capture("t", CFG, {"name": "x"})
        self.assertEqual(len(fake.calls), 1)
        self.assertEqual(fake.calls[0][1]["parent_id"], 2325)
        self.assertEqual(out["status"], "created")

    # --- class (type_slug) and workflow (journey_slug) -------------------------------------------

    def options_calls(self):
        """The four reads that check a class and workflow against the parent."""
        return [{"id": 2289, "name": "Gaia Evolution Foundation Partnership", "type": "quest"},
                {"config": {"allowed_child_class_slugs": ["mission", "action"]}},
                [{"slug": "quest", "ancestors": ["holon"]},
                 {"slug": "action", "label": "Action", "ancestors": ["holon"]},
                 {"slug": "fancy_action", "label": "Fancy", "ancestors": ["action", "holon"]},
                 {"slug": "mission", "ancestors": ["holon"]}],
                {"items": [{"slug": "action_journey", "name": "Action journey", "step_count": 5},
                           {"slug": "publish-a-post", "name": "Publish a post", "step_count": 8},
                           {"slug": "chat", "name": "Chat", "is_conversation": True}]},
                {"items": []}]

    def made(self, action_id=2600, type_="action", flow="publish-a-post"):
        return {"id": action_id, "slug": "pub", "type": type_, "lifecycle": {"journey_slug": flow}}

    def test_capture_options_lists_classes_the_parent_accepts_with_their_workflows(self):
        fake = FakeApi(*self.options_calls())
        with patch.object(metis_ops, "call", fake):
            out = metis_ops.capture_options("t", 2289)
        self.assertEqual([c["slug"] for c in out["classes"]], ["action", "fancy_action"])
        self.assertEqual([w["slug"] for w in out["classes"][0]["workflows"]], ["action_journey", "publish-a-post"])
        self.assertEqual(out["classes"][1]["workflows"], [])
        self.assertEqual(out["parent_name"], "Gaia Evolution Foundation Partnership")

    def test_capture_with_class_and_workflow_passes_both_and_reads_them_back(self):
        fake = FakeApi(*self.options_calls()[:4], self.made())
        spec = {"name": "Publish my LinkedIn post about the Planetary Adulthood partnership", "parent_id": 2289,
                "type_slug": "action", "journey_slug": "publish-a-post", "due": "2026-12-01"}
        # the class check reads journeys once per class; only the chosen class is looked up after create
        fake.responses.insert(4, {"items": []})
        fake.responses.append({})  # lifecycle/update for the due date
        with patch.object(metis_ops, "call", fake):
            out = metis_ops.capture("t", CFG, spec)
        create = next(c for c in fake.calls if c[0] == "/actions")
        self.assertEqual(create[1]["type_slug"], "action")
        self.assertEqual(create[1]["journey_slug"], "publish-a-post")
        self.assertEqual(out["status"], "created")
        self.assertEqual((out["class"], out["workflow"]), ("action", "publish-a-post"))
        self.assertEqual(fake.calls[-1], ("/holons/2600/lifecycle/update",
                                          {"note": "Captured by Daybook", "follow_up_after": "2026-12-01"}))

    def test_capture_without_class_or_workflow_is_unchanged(self):
        fake = FakeApi({"id": 5, "slug": "x"})
        with patch.object(metis_ops, "call", fake):
            out = metis_ops.capture("t", CFG, {"name": "x"})
        self.assertEqual(fake.calls[0][1], {"parent_id": 2325, "type_slug": "action", "name": "x"})
        self.assertEqual(out, {"status": "created", "action_id": 5, "url": "https://app.the-gathering.earth/x/about/"})

    def test_workflow_alone_means_the_action_class(self):
        fake = FakeApi(*self.options_calls()[:5], self.made())
        with patch.object(metis_ops, "call", fake):
            out = metis_ops.capture("t", CFG, {"name": "x", "parent_id": 2289, "journey_slug": "publish-a-post"})
        self.assertEqual(out["class"], "action")

    def test_unknown_workflow_is_unavailable_and_offers_the_nearest(self):
        fake = FakeApi(*self.options_calls()[:5])
        with patch.object(metis_ops, "call", fake):
            out = metis_ops.capture("t", CFG, {"name": "x", "parent_id": 2289, "journey_slug": "publish-post"})
        self.assertEqual(out["status"], "unavailable")
        self.assertEqual(out["nearest"], {"workflow": ["publish-a-post"]})
        self.assertNotIn("/actions", [c[0] for c in fake.calls])  # nothing was created

    def test_class_the_parent_does_not_accept_is_unavailable(self):
        fake = FakeApi(*self.options_calls()[:5])
        with patch.object(metis_ops, "call", fake):
            out = metis_ops.capture("t", CFG, {"name": "x", "parent_id": 2289, "type_slug": "organisation"})
        self.assertEqual(out["status"], "unavailable")
        self.assertIn("does not accept", out["error"])
        self.assertEqual(out["nearest"]["class"], ["action"])

    def test_dry_run_validates_and_writes_nothing(self):
        fake = FakeApi(*self.options_calls()[:5])
        with patch.object(metis_ops, "call", fake):
            out = metis_ops.capture("t", CFG, {"name": "x", "parent_id": 2289, "journey_slug": "publish-a-post",
                                               "due": "2026-12-01", "dry_run": True})
        self.assertEqual(out["status"], "preview")
        self.assertEqual((out["class"], out["workflow"], out["due"]), ("action", "publish-a-post", "2026-12-01"))
        self.assertEqual(len(fake.calls), 5)

    def test_silent_fallback_to_another_workflow_is_reported_not_hidden(self):
        fake = FakeApi(*self.options_calls()[:5], self.made(flow="action_journey"))
        with patch.object(metis_ops, "call", fake):
            out = metis_ops.capture("t", CFG, {"name": "x", "parent_id": 2289, "journey_slug": "publish-a-post"})
        self.assertEqual((out["status"], out["failed_step"]), ("partial", "verify"))
        self.assertEqual(out["workflow"], "action_journey")

    def test_retry_finds_the_action_and_does_not_convert_it(self):
        existing = {"id": 2489, "name": "x", "url": "u", "type_slug": "action", "journey_slug": "action_journey",
                    "step_slug": "to-do"}
        fake = FakeApi(*self.options_calls()[:5], http_error(409, b'{"code":"duplicate","existing_ids":[2489]}'),
                       grouped(existing), grouped())
        with patch.object(metis_ops, "call", fake):
            out = metis_ops.capture("t", CFG, {"name": "x", "parent_id": 2289, "journey_slug": "publish-a-post"})
        self.assertEqual(out["status"], "duplicate")
        self.assertTrue(out["requested_differs"])
        self.assertEqual(out["journey_slug"], "action_journey")
        self.assertFalse([c for c in fake.calls if c[0].endswith("/update")])

    def test_capture_for_someone_else_sets_responsible(self):
        fake = FakeApi({"id": 6, "slug": "y"})
        with patch.object(metis_ops, "call", fake):
            metis_ops.capture("t", CFG, {"name": "Christine: do the year-close accounting",
                                         "responsible_person_id": 773})
        self.assertEqual(fake.calls[0][1]["responsible_person_id"], 773)

    def test_capture_for_self_omits_responsible(self):
        fake = FakeApi({"id": 6, "slug": "y"})
        with patch.object(metis_ops, "call", fake):
            metis_ops.capture("t", CFG, {"name": "x", "responsible_person_id": CFG["person_id"]})
        self.assertNotIn("responsible_person_id", fake.calls[0][1])

    def test_capture_rejects_bad_responsible(self):
        with self.assertRaises(ValueError):
            metis_ops.capture("t", CFG, {"name": "x", "responsible_person_id": "Christine"})

    def test_capture_duplicate_uses_conflict_ids(self):
        fake = FakeApi(http_error(409, b'{"code":"duplicate","existing_holon_ids":[4]}'),
                       grouped({"id": 4, "name": "x", "url": "/a/4"}))
        with patch.object(metis_ops, "call", fake):
            out = metis_ops.capture("t", CFG, {"name": "x"})
        self.assertEqual((out["status"], out["action_id"], out["url"]), ("duplicate", 4, "/a/4"))
        self.assertEqual(len(fake.calls), 2)

    def test_capture_duplicate_returns_existing(self):
        fake = FakeApi(http_error(409), grouped({"id": 3, "name": "other"}, {"id": 4, "name": "x", "url": "/a/4"}))
        with patch.object(metis_ops, "call", fake):
            out = metis_ops.capture("t", CFG, {"name": "x"})
        self.assertEqual((out["status"], out["action_id"], out["url"]), ("duplicate", 4, "/a/4"))
        self.assertEqual(len(fake.calls), 2)
        self.assertIn("parent_id=2325", fake.calls[1][0])

    def test_capture_partial_failure_reported(self):
        fake = FakeApi({"id": 77, "slug": "mark-venue"}, http_error(400))
        with patch.object(metis_ops, "call", fake):
            out = metis_ops.capture("t", CFG, {"name": "x", "people": [{"person_id": 9, "step": "involved"}]})
        self.assertEqual(out["status"], "partial")
        self.assertEqual(out["action_id"], 77)
        self.assertEqual(out["failed_step"], 3)
        self.assertIn("400", out["error"])

    def existing(self, **kw):
        base = {"id": 77, "name": "x", "url": "/a/77", "info_fields": {}, "people": [], "step_slug": "to-do",
                "follow_up_after": None, "finished_at": None}
        base.update(kw)
        return base

    def test_capture_retry_after_timeout_completes_missing_steps(self):
        spec = {"name": "x", "commitment": True, "people": [{"person_id": 9, "step": "waiting-on-them"}],
                "waiting": True, "due": "2026-12-04"}
        fake = FakeApi(http_error(409, b'{"existing_holon_ids":[77]}'), grouped(self.existing()),
                       {"created": 1, "errors": 0, "items": []}, {})
        with patch.object(metis_ops, "call", fake):
            out = metis_ops.capture("t", CFG, spec)
        self.assertEqual(out["status"], "duplicate")
        self.assertEqual(out["completed"], [3, 4])
        self.assertEqual([c[0] for c in fake.calls[2:]], ["/holons/77/memberships:bulk-add",
                                                         "/holons/77/lifecycle/update"])

    def test_capture_duplicate_already_complete_makes_no_writes(self):
        spec = {"name": "x", "commitment": True, "people": [{"person_id": 9, "step": "waiting-on-them"}],
                "waiting": True, "due": "2026-12-04"}
        done = self.existing(info_fields={"commitment": True}, step_slug="waiting", follow_up_after="2026-12-04",
                             people=[{"id": 9, "name": "M", "step_slug": "waiting-on-them"}])
        fake = FakeApi(http_error(409, b'{"existing_holon_ids":[77]}'), grouped(done))
        with patch.object(metis_ops, "call", fake):
            out = metis_ops.capture("t", CFG, spec)
        self.assertEqual((out["status"], out["completed"]), ("duplicate", []))
        self.assertEqual(len(fake.calls), 2)

    def test_capture_duplicate_of_finished_action_says_so_and_writes_nothing(self):
        fin = self.existing(step_slug="done", finished_at="2026-11-20T10:00:00Z")
        fake = FakeApi(http_error(409, b'{"existing_holon_ids":[77]}'), grouped(fin))
        with patch.object(metis_ops, "call", fake):
            out = metis_ops.capture("t", CFG, {"name": "x", "commitment": True})
        self.assertEqual(out["status"], "duplicate")
        self.assertTrue(out["finished"])
        self.assertEqual(out["step_slug"], "done")
        self.assertEqual(len(fake.calls), 2)

    def test_capture_allow_duplicate_is_sent(self):
        fake = FakeApi({"id": 5, "slug": "x"})
        with patch.object(metis_ops, "call", fake):
            metis_ops.capture("t", CFG, {"name": "x", "allow_duplicate": True})
        self.assertTrue(fake.calls[0][1]["allow_duplicate"])

    def test_capture_step_timeout_is_partial(self):
        from urllib.error import URLError
        fake = FakeApi({"id": 77, "slug": "x"}, URLError("timed out"))
        with patch.object(metis_ops, "call", fake):
            out = metis_ops.capture("t", CFG, {"name": "x", "people": [{"person_id": 9, "step": "involved"}]})
        self.assertEqual((out["status"], out["failed_step"], out["action_id"]), ("partial", 3, 77))

    def test_capture_same_source_link_found_before_create(self):
        fake = FakeApi(grouped(self.existing(name="old wording", info_fields={"source_link": "https://mail/1"})))
        with patch.object(metis_ops, "call", fake):
            out = metis_ops.capture("t", CFG, {"name": "new wording", "source_link": "https://mail/1"})
        self.assertEqual((out["status"], out["action_id"]), ("duplicate", 77))
        self.assertIn("info_field=source_link:https%3A%2F%2Fmail%2F1", fake.calls[0][0])
        self.assertNotIn("parent_id", fake.calls[0][0])  # found even after a move out of the Inbox
        self.assertEqual(len(fake.calls), 1)

    def test_capture_conflict_beyond_list_cap_reads_holon_and_never_reopens_it(self):
        holon = {"id": 77, "name": "x", "slug": "x", "info_fields": {},
                 "lifecycle": {"step_slug": "done", "finished": True, "follow_up_after": None}}
        fake = FakeApi(http_error(409, b'{"existing_holon_ids":[77]}'), grouped(), grouped(), holon)
        with patch.object(metis_ops, "call", fake):
            out = metis_ops.capture("t", CFG, {"name": "x", "waiting": True, "note": "n"})
        self.assertEqual((out["status"], out["finished"], out["step_slug"]), ("duplicate", True, "done"))
        self.assertEqual([c[0] for c in fake.calls[1:]],
                         ["/actions?parent_id=2325&finished=open&responsible=any",
                          "/actions?parent_id=2325&finished=all&responsible=any", "/holons/77"])

    def test_capture_conflict_beyond_list_cap_completes_only_what_is_missing(self):
        holon = {"id": 77, "name": "x", "slug": "x", "info_fields": {"commitment": True},
                 "lifecycle": {"step_slug": "to-do", "finished": False, "follow_up_after": "2026-12-04"}}
        fake = FakeApi(http_error(409, b'{"existing_holon_ids":[77]}'), grouped(), grouped(), holon,
                       {"created": 0, "errors": 0, "items": [{"person_id": 9, "outcome": "already_present"}]})
        spec = {"name": "x", "commitment": True, "due": "2026-12-04", "note": "first time only",
                "people": [{"person_id": 9, "step": "involved"}]}
        with patch.object(metis_ops, "call", fake):
            out = metis_ops.capture("t", CFG, spec)
        self.assertEqual((out["status"], out["completed"], out["url"]),
                         ("duplicate", [3], "https://app.the-gathering.earth/x/about/"))
        self.assertEqual(fake.calls[-1][0], "/holons/77/memberships:bulk-add")

    def test_capture_bulk_add_item_errors_are_partial(self):
        fake = FakeApi({"id": 77, "slug": "x"},
                       {"created": 0, "errors": 1, "items": [{"person_id": 9, "outcome": "error", "error": "not found"}]})
        with patch.object(metis_ops, "call", fake):
            out = metis_ops.capture("t", CFG, {"name": "x", "people": [{"person_id": 9, "step": "involved"}]})
        self.assertEqual((out["status"], out["failed_step"]), ("partial", 3))
        self.assertIn("not found", out["error"])

    def test_link_people_reports_item_errors(self):
        fake = FakeApi({"created": 0, "errors": 1, "items": [{"person_id": 9, "outcome": "error", "error": "nope"}]})
        with patch.object(metis_ops, "call", fake), self.assertRaises(ValueError):
            metis_ops.link_people("t", CFG, 77, [{"person_id": 9, "step": "waiting-on-them"}])
        self.assertEqual(fake.calls[0][1]["items"], [{"person_id": 9, "step_slug": "waiting-on-them"}])

    def test_capture_blank_name_raises_before_calls(self):
        fake = FakeApi()
        with patch.object(metis_ops, "call", fake), self.assertRaises(ValueError):
            metis_ops.capture("t", CFG, {"name": "  "})
        self.assertEqual(fake.calls, [])

    def test_capture_bad_person_step_raises_before_calls(self):
        fake = FakeApi()
        with patch.object(metis_ops, "call", fake), self.assertRaises(ValueError):
            metis_ops.capture("t", CFG, {"name": "x", "people": [{"person_id": 1, "step": "boss"}]})
        self.assertEqual(fake.calls, [])

    def test_record_unknown_outcome_raises_before_calls(self):
        fake = FakeApi()
        with patch.object(metis_ops, "call", fake), self.assertRaises(ValueError):
            metis_ops.record("t", 1, "maybe", "n")
        self.assertEqual(fake.calls, [])

    def test_record_done_moves_step(self):
        fake = FakeApi({})
        with patch.object(metis_ops, "call", fake):
            metis_ops.record("t", 8, "done", "Sent it")
        self.assertEqual(fake.calls[0], ("/holons/8/lifecycle/update", {"note": "Sent it", "step_slug": "done"}))

    def test_record_defer_never_sends_date(self):
        fake = FakeApi({})
        with patch.object(metis_ops, "call", fake):
            metis_ops.record("t", 8, "todo", "later")
        self.assertNotIn("follow_up_after", fake.calls[0][1])
        self.assertEqual(fake.calls[0][1]["step_slug"], "to-do")

    def test_record_note_has_no_step(self):
        fake = FakeApi({})
        with patch.object(metis_ops, "call", fake):
            metis_ops.record("t", 8, "note", "progress", due="2026-12-01")
        self.assertEqual(fake.calls[0][1], {"note": "progress", "follow_up_after": "2026-12-01"})

    def test_link_collaborators_uses_collaborators_journey(self):
        fake = FakeApi({"created": 2, "errors": 0, "items": []})
        with patch.object(metis_ops, "call", fake):
            metis_ops.link_collaborators("t", 2336, [640, 54])
        self.assertEqual(fake.calls[0], ("/holons/2336/memberships:bulk-add", {
            "journey": "collaborators", "items": [{"person_id": 640, "step_slug": "collaborator"},
                                                 {"person_id": 54, "step_slug": "collaborator"}]}))

    def test_link_collaborators_rejects_bad_ids_before_calls(self):
        fake = FakeApi()
        with patch.object(metis_ops, "call", fake), self.assertRaises(ValueError):
            metis_ops.link_collaborators("t", 2336, ["Pavel"])
        self.assertEqual(fake.calls, [])

    def test_collaborator_view_splits_shared_work(self):
        def act(i, step="to-do", finished_at=None, people=(), **kw):
            return {"id": i, "name": f"a{i}", "url": f"https://x/{i}", "step_slug": step,
                    "finished_at": finished_at, "people": list(people), "responsible_person_id": 52, **kw}
        pavel = {"id": 640, "step_slug": "promised-to-them"}
        memberships = {"items": [
            {"journey_slug": "collaborators", "holon": {"id": 10, "type": "quest", "name": "Q", "slug": "q"}},
            # A mission under a linked quest is covered by the quest: not read twice.
            {"journey_slug": "collaborators", "holon": {"id": 11, "type": "mission", "parent_id": 10, "name": "M"}},
            {"journey_slug": "team", "holon": {"id": 99, "type": "organisation", "name": "Org"}},
        ], "has_more": False}
        quest_actions = grouped(act(1), act(2, "done", "2026-11-20T10:00:00Z"),
                                act(3, "done", "2026-11-01T10:00:00Z"), act(4, "retired", "2026-11-21T10:00:00Z"),
                                act(5, people=[pavel]))
        linked = grouped(act(5, people=[pavel]), act(6, "waiting", people=[{"id": 640, "step_slug": "waiting-on-them"}]))
        done_notes = {"items": [{"body": "Bulk API added 1 People"},
                                {"body": "Done: it is the comms plan, now in this quest.\n\n— via API"},
                                {"body": "Action created: a2"}]}
        fake = FakeApi({"id": 640, "name": "Pavel", "contact": {"email": "p@x"}}, memberships, quest_actions, linked,
                       done_notes)
        with patch.object(metis_ops, "call", fake):
            view = metis_ops.collaborator_view("t", CFG, 640, date(2026, 11, 15))
        self.assertEqual([c[0].split("?")[0] for c in fake.calls],
                         ["/people/640", "/people/640/memberships", "/actions", "/actions", "/holons/2/notes"])
        self.assertEqual(view["person"], {"id": 640, "name": "Pavel", "email": "p@x"})
        self.assertEqual(len(view["quests"]), 1)
        q = view["quests"][0]
        self.assertEqual([a["action_id"] for a in q["open"]], [1, 5])
        self.assertEqual([a["action_id"] for a in q["done_since"]], [2])  # 3 is too old, 4 was retired
        self.assertEqual([a["action_id"] for a in view["promised_to_them"]], [5])
        self.assertEqual([a["action_id"] for a in view["waiting_on_them"]], [6])
        self.assertEqual([a["action_id"] for a in view["other_open"]], [6])  # outside the linked quests
        self.assertEqual(q["open"][1]["their_step"], "promised-to-them")
        self.assertEqual(q["done_since"][0]["done_note"], "Done: it is the comms plan, now in this quest.")

    # --- action-start -------------------------------------------------------------

    def test_start_moves_to_in_progress_with_note(self):
        fake = FakeApi({})
        with patch.object(metis_ops, "call", fake):
            out = metis_ops.start("t", 8, "Started: draft it", "to-do")
        self.assertEqual(fake.calls, [("/holons/8/lifecycle/update",
                                       {"note": "Started: draft it", "step_slug": "in-progress"})])
        self.assertEqual((out["moved"], out["step_slug"]), (True, "in-progress"))

    def test_start_on_an_action_already_in_progress_writes_the_note_only(self):
        fake = FakeApi({})
        with patch.object(metis_ops, "call", fake):
            out = metis_ops.start("t", 8, "Started: again", "in-progress")
        self.assertEqual(fake.calls, [("/holons/8/lifecycle/update", {"note": "Started: again"})])
        self.assertEqual((out["moved"], out["step_slug"]), (False, "in-progress"))

    def test_start_falls_back_to_a_note_when_the_move_is_refused(self):
        fake = FakeApi(http_error(400), {})
        with patch.object(metis_ops, "call", fake):
            out = metis_ops.start("t", 8, "Started: x", "waiting")
        self.assertEqual(fake.calls[1], ("/holons/8/lifecycle/update", {"note": "Started: x"}))
        self.assertEqual((out["moved"], out["step_slug"]), (False, "waiting"))
        self.assertIn("HTTP 400", out["move_error"])

    def test_record_paused_moves_back_to_to_do(self):
        fake = FakeApi({})
        with patch.object(metis_ops, "call", fake):
            metis_ops.record("t", 8, "paused", "Outline done; next: write")
        self.assertEqual(fake.calls[0][1]["step_slug"], "to-do")

    def test_done_note_skips_the_start_note(self):
        fake = FakeApi({"items": [{"body": "Started: draft it"}, {"body": "Sent the deck"}]})
        with patch.object(metis_ops, "call", fake):
            self.assertEqual(metis_ops._done_note("t", 8), "Sent the deck")

    def test_action_brief_reads_chain_people_and_notes(self):
        holon = {"id": 8, "name": "Send Pavel the update", "slug": "send-pavel", "type": "action",
                 "parent_id": 20, "description": "<p><strong>Done when</strong> sent.</p>",
                 "lifecycle": {"step_slug": "to-do", "follow_up_after": "2026-12-01T00:00:00Z"}}
        fake = FakeApi(holon,
                       {"id": 20, "name": "Comms", "type": "quest", "parent_id": 30},
                       {"id": 30, "name": "Vorski Imagineering", "type": "organisation", "parent_id": None},
                       {"items": [{"person": {"id": 640, "name": "Pavel"}, "journey_slug": "action-people",
                                   "step_slug": "promised-to-them"},
                                  {"person": {"id": 9, "name": "Other"}, "journey_slug": "x", "step_slug": "y"}]},
                       {"items": [{"body": "Captured by Daybook", "created_at": "2026-11-29T10:00:00Z"},
                                  {"body": "Drafted half", "created_at": "2026-11-30T10:00:00Z"}]})
        with patch.object(metis_ops, "call", fake):
            b = metis_ops.action_brief("t", 8)
        self.assertEqual((b["name"], b["step_slug"], b["due"], b["done_when"]),
                         ("Send Pavel the update", "to-do", "2026-12-01", "Done when sent."))
        self.assertEqual(b["where"], [{"id": 30, "name": "Vorski Imagineering", "type": "organisation"},
                                      {"id": 20, "name": "Comms", "type": "quest"}])
        self.assertEqual(b["people"], [{"person_id": 640, "name": "Pavel", "step": "promised-to-them"}])
        self.assertEqual([n["body"] for n in b["notes"]], ["Drafted half"])
        self.assertEqual(b["url"], "https://app.the-gathering.earth/send-pavel/about/")


if __name__ == "__main__":
    unittest.main()
