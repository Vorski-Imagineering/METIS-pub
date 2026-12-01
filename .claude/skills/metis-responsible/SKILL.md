---
name: metis-responsible
description: >
  Use when the user asks what someone is responsible for or has on their plate in METIS:
  "what actions does Zainab have", "show me everything Wasay owns", "what's on Alejandra",
  "list my actions", "who is responsible for what". Gives one grouped, clickable report.
---

# What is this person responsible for?

1. **Resolve the person** from `settings/people.md` first (see `AGENTS.md`); otherwise
   `GET /search?q=<name>&types=person` and ask if more than one fits. "My" / "me" is the
   caller: `GET /auth/whoami`.
2. **Run the report** (it makes the live calls itself; don't re-derive them):
   ```bash
   python3 automation/metis/responsible.py <person id>            # open work
   python3 automation/metis/responsible.py <person id> --finished # also done and retired
   ```
3. **Paste its Markdown output into your answer as it is**: quests and missions they own,
   then actions grouped by quest › mission, each name a link to its METIS page, with step and
   follow-up date (overdue open items marked ⚠). Don't rebuild the table by hand, don't drop
   the links, and don't add a local file or HTML copy: METIS is the source and a copy goes stale.
4. Add one line of your own only for what stands out (overdue items, an odd leftover such as a
   "ZZ TEST" record). Say that "linked to" actions (someone a message goes to) are not counted.

## Why `responsible`, not `person`

`GET /actions?person=<id>` returns only actions the person is *linked to* through a
membership. What they own is `responsible=<id>`. Using `person` once reported 1 action for
someone who owned 5. The script uses `responsible`; keep it that way.

## HTML?

Markdown in chat is the default: it is clickable, instant and matches `/metis-start`. Only if
the user asks for a page to share or keep open, render the same data as a private Artifact,
and say it is a dated snapshot.
