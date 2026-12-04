import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import contextmanager, redirect_stderr, redirect_stdout
from datetime import date, datetime, timezone
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import daybook
import daybook_files as df

DAY = "2026-11-30"
CFG = {"holder_id": 2324, "inbox_quest_id": 2325, "person_id": 52, "people_journey": "action-people"}


@contextmanager
def fake_session():
    yield "tok"


def action(i, name, **kw):
    return {"id": i, "name": name, "url": f"https://x/{i}", "step_slug": "to-do", "info_fields": {},
            "people": [], "quest_id": None, "quest_name": None, "follow_up_after": None, **kw}


class CliTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.env = patch.dict(os.environ, {"DAYBOOK_DIR": self.tmp.name})
        self.env.start()
        self.sess = patch.object(daybook, "metis_session", fake_session)
        self.sess.start()

    def tearDown(self):
        self.sess.stop()
        self.env.stop()
        self.tmp.cleanup()

    def run_cli(self, *args, body=""):
        with patch.object(sys, "argv", ["daybook.py", *args, "--date", DAY]), \
                patch.object(sys, "stdin", io.StringIO(body)):
            with redirect_stdout(io.StringIO()) as out, redirect_stderr(io.StringIO()):
                status = daybook.main()
        return status, json.loads(out.getvalue())

    def init(self):
        status, out = self.run_cli("init", body=json.dumps(CFG))
        self.assertEqual(status, 0)
        # Action 1 is a promise: commitments live in the local file, not in METIS.
        df.set_commitments(date(2026, 11, 30), [{"action_id": 1, "name": "Commit thing", "to": "Ana"}], [])
        return out

    def snapshot(self, truncated=False, done=()):
        return {"open": [action(1, "Commit thing"), action(2, "Other"),
                         action(3, "Third")],
                "focus_quest_ids": [], "done_today_ids": list(done), "truncated": truncated}

    def test_missing_config_exits_2_with_setup_hint(self):
        status, out = self.run_cli("propose", "--minutes", "60")
        self.assertEqual(status, 2)
        self.assertIn("daybook-setup", out["error"])

    def test_init_writes_config_and_rules(self):
        self.assertEqual(self.init(), CFG)
        self.assertIn("how-i-choose", df.read_rules())

    def test_propose_always_lists_every_overdue_action_whatever_the_capacity(self):
        self.init()
        snap = self.snapshot()
        snap["open"] = [action(1, "Commit thing", follow_up_after="2026-11-28"),
                        action(2, "Old chase", step_slug="waiting", follow_up_after="2026-11-20"),
                        action(3, "Due today", follow_up_after=DAY),
                        action(4, "Undated"),
                        action("outreach:9", "Failed send", outreach_status="failed",
                               follow_up_after="2026-11-26")]
        with patch.object(daybook.metis_ops, "snapshot", return_value=snap):
            _, out = self.run_cli("propose", "--minutes", "0")
        self.assertEqual([i["action_id"] for i in out["overdue"]], [2, "outreach:9", 1])
        self.assertEqual([i["days_overdue"] for i in out["overdue"]], [10, 4, 2])

    def test_commit_plan_reports_overdue_actions_left_off_the_plan(self):
        self.init()
        snap = self.snapshot()
        snap["open"] = [action(1, "Commit thing", follow_up_after="2026-11-28"),
                        action(2, "Other", follow_up_after="2026-11-27"),
                        action(3, "Third", follow_up_after="2026-11-26")]
        with patch.object(daybook.metis_ops, "snapshot", return_value=snap):
            self.run_cli("propose", "--minutes", "90")
        _, out = self.run_cli("commit-plan", body=json.dumps({"today": [1], "not_today": [2]}))
        self.assertEqual(out["overdue_missing"], [3])

    def test_propose_logs_proposed_and_passes_truncated(self):
        self.init()
        with patch.object(daybook.metis_ops, "snapshot", return_value=self.snapshot(truncated=True)):
            status, out = self.run_cli("propose", "--minutes", "90")
        self.assertEqual(status, 0)
        self.assertTrue(out["truncated"])
        self.assertEqual([i["action_id"] for i in out["today"]], [1, 2])
        self.assertEqual(out["today"][0]["reason"], "commitment")
        self.assertEqual([i["action_id"] for i in out["not_today"]], [3])
        events, _ = df.read_events(date(2026, 11, 30))
        self.assertEqual([e["action_id"] for e in events if e["kind"] == "proposed"], [1, 2])

    def test_outreach_plan_focus_and_completion_use_queue_status(self):
        self.init()
        outreach = action("outreach:1", "Send message", quest_name="Outreach", outreach_status="pending",
                          scheduled_for=None)
        future = action("outreach:2", "Check connection", outreach_status="pending",
                        follow_up_after="2026-12-01")
        failed = action("outreach:3", "Request connection", outreach_status="failed")
        snap = self.snapshot()
        snap["open"] += [outreach, future, failed]
        with patch.object(daybook.metis_ops, "snapshot", return_value=snap):
            status, proposal = self.run_cli("propose")
        self.assertEqual(status, 0)
        self.assertIn("outreach:1", [item["action_id"] for item in proposal["today"]])
        self.assertEqual({item["action_id"] for item in proposal["not_today"]}, {"outreach:2", "outreach:3"})
        plan = {"today": ["outreach:1", 1], "not_today": ["outreach:2"],
                "reasons": {"outreach:2": "scheduled tomorrow"}}
        self.assertEqual(self.run_cli("commit-plan", body=json.dumps(plan))[0], 0)
        spec = {"action_id": "outreach:1", "outcome": "done"}
        with patch.object(daybook.metis_ops, "outreach_detail", return_value=outreach) as detail:
            self.assertEqual(self.run_cli("next")[1]["next"]["outreach_status"], "pending")
            self.assertEqual(self.run_cli("record", body=json.dumps(spec))[0], 1)
            detail.return_value = dict(outreach, outreach_status="done")
            self.assertTrue(self.run_cli("record", body=json.dumps(spec))[1]["ticked"])
        self.assertEqual(self.run_cli("next")[1]["next"]["action_id"], 1)
        snap["done_today_ids"] = ["outreach:1"]
        snap["outreach_done_today"] = [outreach]
        with patch.object(daybook.metis_ops, "snapshot", return_value=snap):
            status, closed = self.run_cli("close")
        self.assertEqual(status, 0)
        self.assertEqual(closed["metrics"]["planned_done"], 1)
        self.assertEqual(closed["outreach_done_today"][0]["action_id"], "outreach:1")
        self.assertEqual([item["action_id"] for item in closed["planned_not_done"]], [1])

    def test_commit_plan_logs_chosen_and_dropped_with_reason(self):
        self.init()
        with patch.object(daybook.metis_ops, "snapshot", return_value=self.snapshot()):
            self.run_cli("propose", "--minutes", "90")
        plan = {"today": [1, 3], "not_today": [2], "reasons": {"2": "blocked on Ana"},
                "blocks": [{"start": "09:00", "end": "10:30", "action_ids": [1, 3]}]}
        status, out = self.run_cli("commit-plan", body=json.dumps(plan))
        self.assertEqual(status, 0)
        events, _ = df.read_events(date(2026, 11, 30))
        self.assertEqual(sorted(e["action_id"] for e in events if e["kind"] == "chosen"), [1, 3])
        dropped = [e for e in events if e["kind"] == "dropped"]
        self.assertEqual([(e["action_id"], e["reason"]) for e in dropped], [(2, "blocked on Ana")])
        text = df.ensure_day(date(2026, 11, 30)).read_text(encoding="utf-8")
        self.assertIn("- [ ] Commit thing (#1) https://x/1", text)
        self.assertIn("- [ ] Third (#3) https://x/3", text)
        self.assertIn("09:00–10:30", text)

    def test_record_maps_todo_to_deferred_event_and_writes_log_line(self):
        self.init()
        with patch.object(daybook.metis_ops, "record", return_value={}) as rec:
            status, out = self.run_cli("record", body=json.dumps({"action_id": 7, "outcome": "todo", "note": "tomorrow"}))
        self.assertEqual(status, 0)
        rec.assert_called_once_with("tok", 7, "todo", "tomorrow", None)
        events, _ = df.read_events(date(2026, 11, 30))
        self.assertEqual(events[-1]["kind"], "deferred")
        self.assertIn("- todo (#7): action, tomorrow", df.ensure_day(date(2026, 11, 30)).read_text(encoding="utf-8"))

    def test_record_done_logs_finished_with_minutes(self):
        self.init()
        with patch.object(daybook.metis_ops, "record", return_value={}):
            self.run_cli("record", body=json.dumps({"action_id": 7, "outcome": "done", "note": "sent",
                                                    "actual_min": 50, "estimate_min": 45}))
        events, _ = df.read_events(date(2026, 11, 30))
        self.assertEqual((events[-1]["kind"], events[-1]["actual_min"], events[-1]["estimate_min"]), ("finished", 50, 45))

    def test_close_reports_metrics_and_planned_not_done(self):
        self.init()
        with patch.object(daybook.metis_ops, "snapshot", return_value=self.snapshot()):
            self.run_cli("propose", "--minutes", "90")
        self.run_cli("commit-plan", body=json.dumps({"today": [1, 2], "not_today": [3]}))
        with patch.object(daybook.metis_ops, "snapshot", return_value=self.snapshot(done=[1, 9])):
            status, out = self.run_cli("close")
        self.assertEqual(status, 0)
        self.assertEqual([b["action_id"] for b in out["planned_not_done"]], [2])
        self.assertEqual((out["planned_not_done"][0]["name"], out["planned_not_done"][0]["commitment"]),
                         ("Other", False))
        self.assertEqual(out["metrics"]["planned_done"], 1)
        self.assertEqual(out["metrics"]["unplanned_done"], 1)
        self.assertEqual(out["malformed_log_lines"], 0)

    def test_note_energy_logs_level(self):
        status, _ = self.run_cli("note", body=json.dumps({"section": "Energy", "lines": ["- 13:30 low"], "level": 2}))
        self.assertEqual(status, 0)
        events, _ = df.read_events(date(2026, 11, 30))
        self.assertEqual((events[-1]["kind"], events[-1]["level"]), ("energy", 2))

    def test_goal_sets_replaces_and_clears(self):
        self.init()
        status, out = self.run_cli("goal", body=json.dumps({"goal": "Ship  the Salon app"}))
        self.assertEqual((status, out["goal"]), (0, "Ship the Salon app"))
        self.run_cli("goal", body=json.dumps({"goal": "Finish ASA"}))
        self.assertEqual(df.section_lines(date(2026, 11, 30), "Goal"), ["Finish ASA"])
        self.run_cli("goal", body=json.dumps({"goal": ""}))
        self.assertEqual(df.section_lines(date(2026, 11, 30), "Goal"), [])
        status, out = self.run_cli("goal", body="{}")
        self.assertEqual(status, 1)

    def test_link_command_links_people_with_step_slug(self):
        self.init()
        with patch.object(daybook.metis_ops, "link_people", return_value={"created": 1, "errors": 0}) as link:
            status, out = self.run_cli("link", body=json.dumps(
                {"action_id": 12, "people": [{"person_id": 9, "step": "waiting-on-them"}]}))
        self.assertEqual(status, 0)
        link.assert_called_once_with("tok", CFG, 12, [{"person_id": 9, "step": "waiting-on-them"}])

    def test_link_command_reports_errors(self):
        self.init()
        with patch.object(daybook.metis_ops, "link_people", side_effect=ValueError("could not link person 9")):
            status, out = self.run_cli("link", body=json.dumps({"action_id": 12, "people": []}))
        self.assertEqual(status, 1)
        self.assertIn("person 9", out["error"])

    def test_collaborators_command_links_to_a_quest(self):
        self.init()
        with patch.object(daybook.metis_ops, "link_collaborators", return_value={"created": 1, "errors": 0}) as link:
            status, out = self.run_cli("collaborators", body=json.dumps({"holon_id": 2336, "add": [640]}))
        self.assertEqual(status, 0)
        link.assert_called_once_with("tok", 2336, [640])

    def test_update_starts_from_last_update_and_update_sent_records_it(self):
        self.init()
        view = {"person": {"id": 640, "name": "Pavel"}, "quests": []}
        with patch.object(daybook.metis_ops, "collaborator_view", return_value=view) as cv:
            status, out = self.run_cli("update", body=json.dumps({"person_id": 640}))
        self.assertEqual(status, 0)
        self.assertTrue(out["first_update"])
        self.assertEqual(out["since"], "2026-11-16")  # two weeks before a first update
        self.assertEqual(cv.call_args[0][3], date(2026, 11, 16))
        status, out = self.run_cli("update-sent", body=json.dumps({"person_id": 640, "name": "Pavel"}))
        self.assertEqual((status, out["date"]), (0, DAY))
        events, _ = df.read_events(date(2026, 11, 30))
        self.assertEqual(events[-1]["kind"], "update_sent")
        with patch.object(daybook.metis_ops, "collaborator_view", return_value=view):
            status, out = self.run_cli("update", body=json.dumps({"person_id": 640}))
        self.assertEqual((out["since"], out["last_update"], out["first_update"]), (DAY, DAY, False))

    def test_update_needs_integer_person_id(self):
        self.init()
        status, out = self.run_cli("update", body=json.dumps({"person_id": "Pavel"}))
        self.assertEqual(status, 1)

    def test_commit_plan_rerun_replaces_not_duplicates(self):
        self.init()
        with patch.object(daybook.metis_ops, "snapshot", return_value=self.snapshot()):
            self.run_cli("propose", "--minutes", "90")
        self.run_cli("commit-plan", body=json.dumps({"today": [1, 2], "not_today": [3]}))
        self.run_cli("commit-plan", body=json.dumps({"today": [1, 3], "not_today": [2], "reasons": {"2": "later"}}))
        text = df.ensure_day(date(2026, 11, 30)).read_text(encoding="utf-8")
        self.assertEqual(text.count("Commit thing (#1)"), 1)
        self.assertNotIn("- [ ] Other (#2)", text)
        events, _ = df.read_events(date(2026, 11, 30))
        chosen = [e["action_id"] for e in events if e["kind"] == "chosen"]
        self.assertEqual(sorted(chosen), [1, 2, 3])
        self.assertEqual([e["action_id"] for e in events if e["kind"] == "dropped"], [2])

    def test_commit_plan_keeps_ticks_on_rerun(self):
        self.init()
        with patch.object(daybook.metis_ops, "snapshot", return_value=self.snapshot()):
            self.run_cli("propose", "--minutes", "90")
        self.run_cli("commit-plan", body=json.dumps({"today": [1, 2]}))
        path = df.ensure_day(date(2026, 11, 30))
        path.write_text(path.read_text(encoding="utf-8").replace("- [ ] Commit thing", "- [x] Commit thing"), encoding="utf-8")
        self.run_cli("commit-plan", body=json.dumps({"today": [1, 2, 3]}))
        self.assertIn("- [x] Commit thing (#1)", path.read_text(encoding="utf-8"))

    def test_commit_plan_validates_before_writing(self):
        self.init()
        status, out = self.run_cli("commit-plan", body=json.dumps({"today": [1, None]}))
        self.assertEqual(status, 1)
        self.assertFalse((Path(self.tmp.name) / "days" / f"{DAY}.md").exists())

    def test_close_survives_hand_edited_events(self):
        self.init()
        log = Path(self.tmp.name) / "log"
        log.mkdir(parents=True, exist_ok=True)
        (log / f"{DAY}.jsonl").write_text(
            '{"kind":"chosen"}\n{"kind":"chosen","action_id":[1]}\n{"kind":"chosen","action_id":"2"}\n'
            '{"kind":"chosen","action_id":5}\n', encoding="utf-8")
        with patch.object(daybook.metis_ops, "snapshot", return_value=self.snapshot(done=[5])):
            status, out = self.run_cli("close")
        self.assertEqual(status, 0)
        self.assertEqual(out["malformed_log_lines"], 3)
        self.assertEqual(out["metrics"]["planned_done"], 1)

    def test_propose_passes_open_total_and_close_uses_done_truncated(self):
        self.init()
        snap = dict(self.snapshot(), open_total=140, open_truncated=True, done_truncated=False, truncated=True)
        with patch.object(daybook.metis_ops, "snapshot", return_value=snap):
            _, out = self.run_cli("propose", "--minutes", "90")
        self.assertEqual(out["open_total"], 140)
        self.assertTrue(out["truncated"])
        with patch.object(daybook.metis_ops, "snapshot", return_value=snap):
            _, out = self.run_cli("close")
        self.assertFalse(out["truncated"])

    def test_close_names_promises_and_chases_due(self):
        self.init()
        snap = self.snapshot()
        snap["open"][0]["people"] = [{"id": 9, "name": "Ana", "step_slug": "promised-to-them"}]
        snap["open"].append(action(4, "Mark: venue budget", step_slug="waiting", follow_up_after="2026-11-28",
                                   people=[{"id": 8, "name": "Mark", "step_slug": "waiting-on-them"}]))
        snap["open"].append(action(5, "Later chase", step_slug="waiting", follow_up_after="2026-12-09"))
        self.run_cli("commit-plan", body=json.dumps({"today": [1]}))
        with patch.object(daybook.metis_ops, "snapshot", return_value=snap):
            _, out = self.run_cli("close")
        promise = out["planned_not_done"][0]
        self.assertEqual((promise["commitment"], promise["promised_to"]), (True, ["Ana"]))
        self.assertEqual([(c["action_id"], c["waiting_on"]) for c in out["chase_due"]], [(4, ["Mark"])])

    def test_replan_keeps_ticks_for_tricky_names_and_added_actions(self):
        self.init()
        snap = self.snapshot()
        snap["open"][1]["name"] = "Reply on issue (#887)"
        with patch.object(daybook.metis_ops, "snapshot", return_value=snap):
            self.run_cli("propose", "--minutes", "90")
        self.run_cli("commit-plan", body=json.dumps({"today": [2, 77], "names": {"77": "Call Ana"}}))
        path = df.ensure_day(date(2026, 11, 30))
        path.write_text(path.read_text(encoding="utf-8").replace("- [ ]", "- [x]"), encoding="utf-8")
        self.run_cli("commit-plan", body=json.dumps({"today": [2, 77, 3]}))
        plan = df.section_lines(date(2026, 11, 30), "Plan")
        self.assertEqual(plan[:2], ["- [x] Reply on issue (#887) (#2) https://x/2", "- [x] action (#77)"])
        self.assertTrue(plan[2].startswith("- [ ] Third (#3)"))

    def test_replan_reports_calendar_events_it_replaced(self):
        self.init()
        first = {"today": [1, 2], "blocks": [{"start": "09:00", "end": "10:30", "action_ids": [1], "event_id": "ev1"},
                                             {"start": "11:00", "end": "12:00", "action_ids": [2], "event_id": "ev2"}]}
        _, out = self.run_cli("commit-plan", body=json.dumps(first))
        self.assertEqual(out["replaced_event_ids"], [])
        self.assertIn("· event ev1", "\n".join(df.section_lines(date(2026, 11, 30), "Blocks")))
        again = {"today": [1, 2], "blocks": [first["blocks"][0], {"start": "14:00", "end": "15:00", "action_ids": [2]}]}
        _, out = self.run_cli("commit-plan", body=json.dumps(again))
        self.assertEqual(out["replaced_event_ids"], ["ev2"])
        status, _ = self.run_cli("commit-plan", body=json.dumps(
            {"today": [1], "blocks": [{"start": "9", "end": "10", "event_id": "two words"}]}))
        self.assertEqual(status, 1)

    def test_note_and_event_refuse_bad_input_without_writing(self):
        status, _ = self.run_cli("note", body=json.dumps({"section": "Diary", "lines": "ok day"}))
        self.assertEqual(status, 1)
        self.assertFalse((Path(self.tmp.name) / "days" / f"{DAY}.md").exists())
        status, _ = self.run_cli("note", body=json.dumps({"section": "Energy", "lines": ["x"], "level": "high"}))
        self.assertEqual(status, 1)
        for body in ({"kind": "started"}, {"kind": "day_rating", "level": "4"}, {"kind": "learning", "day": 1}):
            status, _ = self.run_cli("event", body=json.dumps(body))
            self.assertEqual(status, 1, body)
        self.assertEqual(df.read_events(date(2026, 11, 30)), ([], 0))

    def test_rule_replaces_one_learned_file(self):
        self.init()
        status, out = self.run_cli("rule", body=json.dumps({"name": "energy", "text": "# Energy\n\nWork 9–17."}))
        self.assertEqual(status, 0)
        self.assertIn("No pattern recorded yet", out["previous"])
        self.assertEqual(df.read_rules()["energy"], "# Energy\n\nWork 9–17.\n")
        status, _ = self.run_cli("rule", body=json.dumps({"name": "../config", "text": "x"}))
        self.assertEqual(status, 1)

    def test_focus_run_next_record_and_tick(self):
        self.init()
        with patch.object(daybook.metis_ops, "snapshot", return_value=self.snapshot()):
            self.run_cli("propose", "--minutes", "200")
        self.run_cli("commit-plan", body=json.dumps({"today": [1, 2, 3]}))
        _, out = self.run_cli("next")
        self.assertEqual((out["next"]["action_id"], out["next"]["name"], out["left"]), (1, "Commit thing", 3))
        with patch.object(daybook.metis_ops, "record", return_value={}):
            _, rec = self.run_cli("record", body=json.dumps({"action_id": 1, "outcome": "done"}))
            self.assertTrue(rec["ticked"])
            self.run_cli("record", body=json.dumps({"action_id": 2, "outcome": "note", "note": "halfway"}))
            _, out = self.run_cli("next")
            self.assertEqual((out["next"]["action_id"], out["done"], out["left"]), (2, 1, 2))  # a note keeps it next
            _, rec = self.run_cli("record", body=json.dumps({"action_id": 2, "outcome": "waiting", "due": "2026-12-02"}))
            self.assertFalse(rec["ticked"])
        _, out = self.run_cli("next")
        self.assertEqual(out["next"]["action_id"], 3)
        day = date(2026, 11, 30)
        self.assertTrue(df.section_lines(day, "Plan")[0].startswith("- [x] Commit thing (#1)"))
        self.assertEqual(df.section_lines(day, "Log"), ["- done (#1): Commit thing", "- note (#2): Other, halfway",
                                                        "- waiting (#2): Other"])

    def test_next_with_no_plan_says_so(self):
        _, out = self.run_cli("next")
        self.assertEqual((out["planned"], out["next"]), (0, None))

    def test_propose_uses_estimates_from_time_rule(self):
        self.init()
        self.run_cli("rule", body=json.dumps({"name": "time", "text": "# Time\n\n30 minutes per action, 5 minutes per chase."}))
        snap = self.snapshot()
        snap["open"].append(action(4, "Chase Mark", step_slug="waiting", follow_up_after=DAY))
        with patch.object(daybook.metis_ops, "snapshot", return_value=snap):
            _, out = self.run_cli("propose", "--minutes", "300")
        self.assertEqual(out["estimates"], {"action_min": 30, "chase_min": 5, "defaulted": [], "per_action": 0})
        est = {i["action_id"]: i["estimate_min"] for i in out["today"]}
        self.assertEqual((est[1], est[4]), (30, 5))

    def test_estimates_fall_back_per_value(self):
        self.assertEqual(df.estimates({"time": "Calls take 20 minutes per chase."}),
                         {"action_min": 45, "chase_min": 20, "defaulted": ["action"]})
        self.assertEqual(df.estimates({})["defaulted"], ["action", "chase"])
        self.assertEqual(df.estimates({"time": df.DEFAULT_RULES["time"]})["defaulted"], [])

    def week_snapshot(self, **kw):
        ana = {"id": 9, "name": "Ana", "step_slug": "promised-to-them"}
        mark = {"id": 8, "name": "Mark", "step_slug": "waiting-on-them"}
        snap = {"open": [action(2, "Other", quest_id=50, people=[ana]),
                         action(4, "Mark: venue budget", step_slug="waiting", follow_up_after="2026-12-02",
                                quest_id=50, people=[mark])],
                "done": [dict(action(1, "Commit thing", quest_id=50, people=[dict(ana, step_slug="involved")]),
                              step_slug="done", finished_at="2026-11-30T12:00:00+00:00"),
                         dict(action(6, "Unplanned win", quest_id=51), step_slug="done",
                              finished_at="2026-11-29T12:00:00Z"),
                         dict(action(7, "Too old"), step_slug="done", finished_at="2026-11-20T12:00:00+00:00")],
                "quests": [{"id": 51, "name": "Book", "info_fields": {}, "done": 3, "total": 9},
                           {"id": 50, "name": "Venue", "info_fields": {}, "done": 4, "total": 6},
                           {"id": 2325, "name": "Inbox", "info_fields": {}}],
                "open_truncated": False, "done_truncated": True}
        snap.update(kw)
        return snap

    def test_week_aggregates_days_reasons_learnings_quests_and_people(self):
        self.init()
        with patch.object(daybook.metis_ops, "snapshot", return_value=self.snapshot()):
            self.run_cli("propose", "--minutes", "90")
        self.run_cli("commit-plan", body=json.dumps({"today": [1, 2], "not_today": [3], "reasons": {"3": "Blocked"}}))
        self.run_cli("event", body=json.dumps({"kind": "day_rating", "level": 4}))
        self.run_cli("note", body=json.dumps({"section": "Energy", "lines": ["- close: 3"], "level": 3}))
        self.run_cli("note", body=json.dumps({"section": "Learnings", "lines": ["- Calls run long."]}))
        # An earlier day of the week, written by hand: a log and a day file with a reason edited in.
        earlier = date(2026, 11, 26)
        df.log_event(earlier, "proposed", action_id=2, estimate_min=30)
        df.log_event(earlier, "chosen", action_id=2, estimate_min=30)
        df.log_event(earlier, "proposed", action_id=5, estimate_min=30)
        df.log_event(earlier, "dropped", action_id=5, reason=None)
        df.log_event(earlier, "finished", action_id=2, estimate_min=30, actual_min=60)
        df.log_event(earlier, "day_rating", level=2)
        df.replace_section(earlier, "Not today", ["- Fix the site (#5) https://x/5: blocked"])
        df.write_focus(earlier, [(50, "Venue")], [])
        with patch.object(daybook.metis_ops, "week_snapshot", return_value=self.week_snapshot()) as snap:
            status, out = self.run_cli("week")
        self.assertEqual(status, 0)
        self.assertEqual(snap.call_args.args[2], date(2026, 11, 23))
        self.assertEqual((out["start"], out["end"]), ("2026-11-24", "2026-11-30"))
        self.assertEqual([d["date"] for d in out["days"]][0], "2026-11-24")
        self.assertEqual(len(out["days"]), 7)
        today = out["days"][-1]
        self.assertEqual((today["chosen"], today["planned_done"], today["day_rating"]), (2, 1, 4))
        self.assertEqual(out["days"][-2]["unplanned_done"], 1)
        self.assertFalse(out["days"][0]["day_file"] or out["days"][0]["logged"])
        week = out["week"]
        self.assertEqual((week["chosen"], week["planned_done"], week["done"]), (3, 1, 2))
        self.assertAlmostEqual(week["hit_rate"], 1 / 3)
        self.assertEqual((week["estimate_ratio"], week["day_rating_mean"], week["energy_mean"]), (2.0, 3.0, 3.0))
        self.assertEqual([(d["action_id"], d["name"], d["reason"]) for d in out["dropped"]],
                         [(5, None, "blocked"), (3, "Third", "Blocked")])
        self.assertEqual(out["dropped_reasons"], [["blocked", 2]])
        self.assertEqual([(r["action_id"], r["days_planned"], r["done"]) for r in out["replanned"]], [(2, 2, False)])
        self.assertEqual(out["learnings"], [{"date": "2026-11-30", "text": "- Calls run long."}])
        self.assertEqual([a["action_id"] for a in out["done"]], [1, 6])
        self.assertEqual([(q["quest_id"], q["focus"], q["done_this_week"], q["open_mine"], q["inbox"])
                          for q in out["quests"]],
                         [(50, True, 1, 2, False), (51, False, 1, 0, False), (2325, False, 0, 0, True)])
        ana, mark = out["collaborators"]
        self.assertEqual((ana["name"], [a["action_id"] for a in ana["done_this_week"]],
                          [a["action_id"] for a in ana["promised_to_them"]]), ("Ana", [1], [2]))
        self.assertEqual((mark["name"], mark["waiting_on_them"][0]["due"]), ("Mark", "2026-12-02"))
        self.assertIn("how-i-choose", out["rules"])
        self.assertEqual(snap.call_args.kwargs["focus_quests"], [{"quest_id": 50, "name": "Venue"}])
        self.assertEqual(snap.call_args.kwargs["commitment_ids"], [1])
        self.assertEqual(out["commitments"], [{"action_id": 1, "name": "Commit thing"}])
        self.assertEqual(out["truncated"], {"open": False, "done": True})
        self.assertFalse((Path(self.tmp.name) / "days" / "2026-11-24.md").exists())

    def test_week_with_an_empty_week_gives_nones_not_errors(self):
        self.init()
        with patch.object(daybook.metis_ops, "week_snapshot",
                          return_value=self.week_snapshot(open=[], done=[], quests=[])):
            status, out = self.run_cli("week")
        self.assertEqual(status, 0)
        self.assertEqual((out["week"]["chosen"], out["week"]["hit_rate"], out["week"]["day_rating_mean"]),
                         (0, None, None))
        self.assertEqual((out["dropped"], out["learnings"], out["collaborators"]), ([], [], []))

    def test_week_needs_config(self):
        status, out = self.run_cli("week")
        self.assertEqual(status, 2)

    def test_focus_sets_and_clears_in_the_week_file_and_logs(self):
        self.init()
        status, out = self.run_cli("focus", body=json.dumps(
            {"set": [{"quest_id": 50, "name": "Venue"}, 51], "clear": [52]}))
        self.assertEqual(status, 0)
        self.assertEqual((out["week"], out["added"], out["cleared"]), ("2026-W49", [50, 51], []))
        text = (Path(self.tmp.name) / "weeks" / "2026-W49.md").read_text()
        self.assertIn("- Venue (#50)", text)
        status, out = self.run_cli("focus", body=json.dumps({"clear": [51]}))
        self.assertEqual([q["quest_id"] for q in out["quests"]], [50])
        events, _ = df.read_events(date(2026, 11, 30))
        self.assertEqual([(e["quest_id"], e["focus"]) for e in events if e["kind"] == "focus_changed"],
                         [(50, True), (51, True), (51, False)])

    def test_focus_carries_into_later_weeks_until_changed(self):
        df.write_focus(date(2026, 11, 30), [(50, "Venue")], [])
        later = df.read_focus(date(2026, 12, 16))
        self.assertEqual((later["week"], later["from_week"], later["carried"]), ("2026-W51", "2026-W49", True))
        self.assertEqual([q["quest_id"] for q in later["quests"]], [50])
        # Setting a later week starts from what is in force and leaves the earlier file alone.
        df.write_focus(date(2026, 12, 14), [(60, "Book")], [50])
        self.assertEqual([q["quest_id"] for q in df.read_focus(date(2026, 12, 14))["quests"]], [60])
        self.assertEqual([q["quest_id"] for q in df.read_focus(date(2026, 11, 30))["quests"]], [50])
        self.assertEqual(df.read_focus(date(2026, 11, 2))["quests"], [])

    def test_propose_ranks_the_local_focus_quests(self):
        self.init()
        df.write_focus(date(2026, 11, 30), [(50, "Venue")], [])
        snap = self.snapshot()
        snap["open"][2]["quest_id"] = 50
        with patch.object(daybook.metis_ops, "snapshot", return_value=snap) as call:
            _, out = self.run_cli("propose", "--minutes", "90")
        self.assertEqual(call.call_args.kwargs["commitment_ids"], [1])
        self.assertEqual([(i["action_id"], i["reason"]) for i in out["today"]], [(1, "commitment"), (3, "focus quest")])
        self.assertEqual(out["focus"]["quests"], [{"quest_id": 50, "name": "Venue"}])

    def test_focus_refuses_bad_input(self):
        self.init()
        for body in ({}, {"set": [50], "clear": [50]}, {"set": ["50"]}, {"set": 50}):
            status, _ = self.run_cli("focus", body=json.dumps(body))
            self.assertEqual(status, 1, body)
        self.assertFalse((Path(self.tmp.name) / "weeks").exists())

    def test_capture_commitment_goes_to_the_local_file_not_metis(self):
        self.init()
        with patch.object(daybook.metis_ops, "capture", return_value={"status": "created", "action_id": 77}) as cap:
            status, out = self.run_cli("capture", body=json.dumps(
                {"name": "Send Ana the contract", "commitment": True, "promised_to": "Ana Silva"}))
        self.assertEqual((status, out["commitment"]), (0, True))
        self.assertTrue(cap.called)
        self.assertEqual(df.read_commitments()[77]["name"], "Send Ana the contract")
        self.assertIn(": to Ana Silva, since 2026-11-30", df.read_commitments()[77]["line"])

    def test_capture_of_a_finished_duplicate_adds_no_commitment(self):
        self.init()
        with patch.object(daybook.metis_ops, "capture",
                          return_value={"status": "duplicate", "action_id": 78, "finished": True}):
            self.run_cli("capture", body=json.dumps({"name": "x", "commitment": True}))
        self.assertNotIn(78, df.read_commitments())

    def test_commitment_command_and_done_clears_it(self):
        self.init()
        status, out = self.run_cli("commitment", body=json.dumps(
            {"set": [{"action_id": 2, "name": "Other", "to": "Mark"}], "clear": [99]}))
        self.assertEqual((status, out["added"], out["cleared"], out["open"]), (0, [2], [], [1, 2]))
        with patch.object(daybook.metis_ops, "record", return_value={}):
            _, rec = self.run_cli("record", body=json.dumps({"action_id": 1, "outcome": "done", "note": "sent"}))
        self.assertTrue(rec["commitment_cleared"])
        self.assertEqual(sorted(df.read_commitments()), [2])
        for body in ({}, {"set": [{"name": "no id"}]}, {"set": [2]}):
            status, _ = self.run_cli("commitment", body=json.dumps(body))
            self.assertEqual(status, 1, body)

    def test_estimate_command_feeds_propose_and_done_clears_it(self):
        self.init()
        status, out = self.run_cli("estimate", body=json.dumps(
            {"set": [{"action_id": 1, "minutes": 120, "name": "Build the app"}]}))
        self.assertEqual((status, out["set"], out["estimates"]), (0, [1], {"1": 120}))
        self.assertIn("- Build the app (#1): 120 min", (Path(self.tmp.name) / "estimates.md").read_text())
        snap = {"open": [action(1, "Build the app"), action(2, "Other")], "truncated": False}
        with patch.object(daybook.metis_ops, "snapshot", return_value=snap):
            _, prop = self.run_cli("propose", "--minutes", "600")
        mins = {i["action_id"]: i["estimate_min"] for i in prop["today"]}
        self.assertEqual((mins[1], mins[2], prop["estimates"]["per_action"]), (120, 45, 1))
        with patch.object(daybook.metis_ops, "record", return_value={}):
            self.run_cli("record", body=json.dumps({"action_id": 1, "outcome": "done", "note": "built"}))
        self.assertEqual(df.read_estimates(), {})
        for body in ({}, {"set": [{"action_id": 1}]}, {"set": [{"action_id": 1, "minutes": 0}]},
                     {"set": [{"action_id": True, "minutes": 5}]}):
            status, _ = self.run_cli("estimate", body=json.dumps(body))
            self.assertEqual(status, 1, body)

    def test_activity_spans_from_prompt_log(self):
        self.init()
        folder = Path(self.tmp.name) / "activity"
        folder.mkdir()
        stamps = ["09:00", "09:20", "09:45", "13:00", "13:10"]
        lines = [json.dumps({"ts": f"{DAY}T{t}:00+00:00", "agent": "claude"}) for t in stamps]
        (folder / f"{DAY}.jsonl").write_text("\n".join(lines + ["not json"]) + "\n")
        status, out = self.run_cli("activity")
        self.assertEqual((status, out["prompts"], out["first"], out["last"]), (0, 5, "09:00", "13:10"))
        self.assertEqual([(s["start"], s["end"], s["minutes"]) for s in out["spans"]],
                         [("09:00", "09:50", 50), ("13:00", "13:15", 15)])
        self.assertEqual(out["working_min"], 65)
        empty = df.activity_spans(df.read_activity(date(2026, 12, 1)))
        self.assertEqual((empty["prompts"], empty["spans"], empty["first"]), (0, [], None))

    def test_bad_stdin_json_exits_1(self):
        self.init()
        status, out = self.run_cli("capture", body="{not json")
        self.assertEqual(status, 1)
        self.assertIn("error", out)

    # --- action-start / action-done -----------------------------------------------

    BRIEF = {"action_id": 7, "name": "Write the brief", "step_slug": "to-do", "url": "https://x/7",
             "where": [], "people": [], "notes": [], "due": None, "done_when": None}

    def start(self, body):
        with patch.object(daybook.metis_ops, "action_brief", return_value=dict(self.BRIEF)), \
                patch.object(daybook.metis_ops, "start",
                             return_value={"moved": True, "step_slug": "in-progress"}) as st:
            status, out = self.run_cli("start", body=json.dumps(body))
        return status, out, st

    def test_start_moves_logs_event_and_log_line_with_block(self):
        self.init()
        self.run_cli("commit-plan", body=json.dumps({"today": [7], "names": {"7": "Write the brief"},
                                                     "blocks": [{"start": "09:00", "end": "10:00", "action_ids": [7]}]}))
        df.set_estimates([{"action_id": 7, "minutes": 45, "name": "Write the brief"}], [])
        status, out, st = self.start({"action_id": 7, "intent": "outline first", "session_id": "s1", "cwd": "/r"})
        self.assertEqual(status, 0)
        st.assert_called_once_with("tok", 7, "Started: outline first", "to-do")
        ev = df.read_events(date(2026, 11, 30))[0][-1]
        self.assertEqual((ev["kind"], ev["session_id"], ev["cwd"], ev["block_start"], ev["estimate_min"]),
                         ("started", "s1", "/r", "09:00", 45))
        self.assertTrue(out["planned"])
        self.assertIn("- started (#7): Write the brief, outline first",
                      df.ensure_day(date(2026, 11, 30)).read_text(encoding="utf-8"))

    def test_start_off_plan_says_so(self):
        self.init()
        _, out, _ = self.start({"action_id": 7})
        self.assertFalse(out["planned"])

    def test_start_refuses_outreach(self):
        self.init()
        status, out = self.run_cli("start", body=json.dumps({"action_id": "outreach:5"}))
        self.assertEqual(status, 1)
        self.assertIn("Outreach", out["error"])

    def write_started(self, aid, ts, **kw):
        path = Path(self.tmp.name) / "log" / f"{DAY}.jsonl"
        path.parent.mkdir(exist_ok=True)
        with path.open("a") as f:
            f.write(json.dumps({"ts": f"{DAY}T{ts}:00+00:00", "kind": "started", "action_id": aid, **kw}) + "\n")

    def test_current_picks_the_session_and_counts_minutes(self):
        self.init()
        self.write_started(7, "09:00", session_id="s1", cwd="/r", name="Seven")
        self.write_started(8, "09:30", session_id="s2", cwd="/r")
        folder = Path(self.tmp.name) / "activity"
        folder.mkdir()
        stamps = ["09:05", "09:20", "10:30", "10:40"]  # 09:20 -> 10:30 is a 70-minute break
        (folder / f"{DAY}.jsonl").write_text("".join(json.dumps({"ts": f"{DAY}T{t}:00+00:00"}) + "\n" for t in stamps))
        now = datetime(2026, 11, 30, 10, 45, tzinfo=timezone.utc)
        with patch.object(daybook, "_now", return_value=now):
            status, out = self.run_cli("current", body=json.dumps({"session_id": "s1"}))
            _, newest = self.run_cli("current", body=json.dumps({}))
        self.assertEqual((status, out["action_id"], out["wall_min"]), (0, 7, 105))
        self.assertEqual(out["active_min"], 35)  # 09:00-09:20 and 10:30-10:45
        self.assertEqual(newest["action_id"], 8)

    def test_current_ignores_ended_sessions_and_sums_earlier_pauses(self):
        self.init()
        self.write_started(7, "08:00", session_id="s0")
        with patch.object(daybook.metis_ops, "record", return_value={}):
            self.run_cli("record", body=json.dumps({"action_id": 7, "outcome": "paused", "note": "half",
                                                    "actual_min": 20, "wall_min": 30}))
        self.write_started(7, "09:00", session_id="s1")
        status, out = self.run_cli("current", body=json.dumps({"session_id": "s0"}))
        self.assertEqual(status, 1)  # s0 has ended
        status, out = self.run_cli("current", body=json.dumps({"session_id": "s1"}))
        self.assertEqual((status, out["earlier_min"], out["sessions"]), (0, 20, 2))

    def test_paused_logs_minutes_and_keeps_the_item_next(self):
        self.init()
        self.run_cli("commit-plan", body=json.dumps({"today": [7], "names": {"7": "Seven"}}))
        with patch.object(daybook.metis_ops, "record", return_value={}) as rec:
            status, _ = self.run_cli("record", body=json.dumps({"action_id": 7, "outcome": "paused",
                                                                "note": "outline done", "actual_min": 25}))
        self.assertEqual(status, 0)
        rec.assert_called_once_with("tok", 7, "paused", "outline done", None)
        ev = df.read_events(date(2026, 11, 30))[0][-1]
        self.assertEqual((ev["kind"], ev["actual_min"]), ("paused", 25))
        _, nxt = self.run_cli("next")
        self.assertEqual(nxt["next"]["action_id"], 7)

    def test_left_counts_remaining_minutes_and_blocks(self):
        self.init()
        self.run_cli("commit-plan", body=json.dumps({
            "today": [7, 8, 9], "names": {"7": "Seven", "8": "Eight", "9": "Nine"},
            "blocks": [{"start": "09:00", "end": "10:00", "action_ids": [7], "event_id": "e1"},
                       {"start": "17:00", "end": "18:00", "action_ids": [8, 9], "event_id": "e2"}]}))
        df.set_estimates([{"action_id": 7, "minutes": 60, "name": "Seven"},
                          {"action_id": 8, "minutes": 30, "name": "Eight"}], [])
        with patch.object(daybook.metis_ops, "record", return_value={}):
            self.run_cli("record", body=json.dumps({"action_id": 7, "outcome": "paused", "note": "n", "actual_min": 40}))
            self.run_cli("record", body=json.dumps({"action_id": 9, "outcome": "done", "note": "n"}))
        now = datetime(2026, 11, 30, 12, 0).astimezone()
        with patch.object(daybook, "_now", return_value=now):
            status, out = self.run_cli("left")
        self.assertEqual(status, 0)
        self.assertEqual([(i["action_id"], i["remaining_min"]) for i in out["left"]], [(7, 20), (8, 30)])
        self.assertEqual(out["left_min"], 50)
        self.assertEqual([b["event_id"] for b in out["blocks"]], ["e2"])  # the 09:00 block is over

    def test_left_with_no_plan_is_empty(self):
        self.init()
        status, out = self.run_cli("left")
        self.assertEqual((status, out["left"], out["left_min"]), (0, [], 0))


if __name__ == "__main__":
    unittest.main()
