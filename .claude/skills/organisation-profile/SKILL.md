---
name: organisation-profile
description: Research an organization from its website or LinkedIn page, show a Markdown profile first, then ask which discovered people to add or link and apply approved METIS changes. Use for adding organizations, website-to-profile requests and enriching organization pages.
---

Read `automation/metis/organisation-profile/README.md`, including its synthesis prompt, before drafting. Paths in that workflow are relative to the repository root.

Use the `metis` skill for record discovery and any authorized writes. The public profile is editorial copy for visitors; source checks and record decisions belong in the private handoff. Follow any request to preview before saving.

For `/organisation-add <URL>`, read `.claude/commands/organisation-add.md`. Use the shared
`profile.py` helper for the Markdown review file, research prompt, read-only matches and
organization save. Show the completed `.md` before asking which people to add/link.
LinkedIn research uses Claude in Chrome and the canonical pacing rules. Complete approved
people, memberships and public-page verification through the METIS skill and browser.
