---
name: organisation-profile
description: Research an organization from its website or LinkedIn page, show a Markdown profile first, then ask which discovered people to add or link and apply approved METIS changes. Use for adding organizations, website-to-profile requests and enriching organization pages.
---

Read the shared [profile workflow](../../../automation/metis/organisation-profile/README.md), including its synthesis prompt, before drafting. Paths in that workflow are relative to the repository root.

Use the `metis` skill for record discovery and any authorized writes. The public profile is editorial copy for visitors; source checks and record decisions belong in the private handoff. Follow any request to preview before saving.

Use the shared `profile.py` helper to create the Markdown review file and research prompt,
inspect matches and save the reviewed organization. Show the completed `.md` before the
people-selection question. Use Codex's live Chrome connector (`mcp__cua_repl`) for LinkedIn
research, following the shared workflow's client adapter and canonical pacing rules.
After approval, complete selected people, memberships and public-page verification with
the METIS skill and browser; the helper does not perform those steps by itself.
