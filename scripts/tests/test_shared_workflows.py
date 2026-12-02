"""Check that discoverable skills reach one maintained workflow on both clients."""

import re
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
CLIENT_SKILLS = (".agents/skills", ".claude/skills")
SHARED_LINK = re.compile(r"^Follow the \[shared workflow\]\(([^)]+)\)\.$", re.MULTILINE)


class SharedWorkflowTests(unittest.TestCase):
    def test_shared_workflow_entry_points(self):
        per_client = [
            {entry.parent.name: entry for entry in (ROOT / directory).glob("*/SKILL.md")}
            for directory in CLIENT_SKILLS
        ]
        codex, claude = per_client
        canonical = {}
        for workflow in (ROOT / "automation").glob("*/workflows/*.md"):
            self.assertNotIn(workflow.stem, canonical, f"Two workflows named {workflow.stem}")
            canonical[workflow.stem] = workflow

        paired = (codex.keys() & claude.keys()) | canonical.keys()
        for entries in per_client:
            paired.update(
                name for name, entry in entries.items()
                if SHARED_LINK.search(entry.read_text(encoding="utf-8"))
            )

        for name in sorted(paired):
            with self.subTest(skill=name):
                self.assertIn(name, codex, "A shared workflow needs a Codex entry")
                self.assertIn(name, claude, "A shared workflow needs a Claude Code entry")
                codex_header, codex_target = self.read_adapter(codex[name])
                claude_header, claude_target = self.read_adapter(claude[name])
                self.assertEqual(codex_header, claude_header, "Skill discovery metadata has drifted")
                self.assertEqual(codex_target, claude_target, "Both entries must use the same workflow")
                if name in canonical:
                    self.assertEqual(codex_target, canonical[name], "Use the canonical workflow file")

    def read_adapter(self, entry):
        frontmatter = entry.read_text(encoding="utf-8").split("---", 2)
        self.assertEqual(len(frontmatter), 3, f"{entry}: missing skill frontmatter")
        _, header, body = frontmatter
        links = SHARED_LINK.findall(body)
        self.assertEqual(len(links), 1, f"{entry}: add one link to the shared workflow")
        self.assertTrue(body.strip().startswith(f"Follow the [shared workflow]({links[0]})."),
                        f"{entry}: put the shared workflow link first")
        target = (entry.parent / links[0]).resolve()
        self.assertTrue(target.is_relative_to(ROOT / "automation"),
                        f"{entry}: the workflow must live in automation/")
        self.assertTrue(target.is_file() and target.suffix == ".md",
                        f"{entry}: missing shared workflow {target}")
        return header, target
