# Research plan for organising and tracking work

Use Daybook as the first place to test practices for capturing work, deciding what matters, and following through. This plan is for the people maintaining the organisation guide and the skills that put it into practice.

## Questions to answer

| Area | What to find out | Where to try it |
|---|---|---|
| Capture and clarify | What is enough information to make a note actionable? How do we tell a next action, a project outcome, a reference item, and an idea to revisit apart? | Setup and capture |
| Organise commitments | How do we keep ownership, dependencies, and promises visible across shared METIS work and private Daybook plans? What belongs in Audax, Outreach, Daybook, or the calendar? | Setup, capture, and weekly review |
| Choose priorities | How should strategic contribution, consequences of delay, commitments, and available capacity affect the choice? How should the choice change when a deadline competes with an important undated action? | Morning triage and weekly review |
| Do the work | When do focus blocks, limiting work in progress, or leaving a note before switching tasks help? How should we estimate time from similar work and adjust the plan after an interruption? | Morning triage and focus |
| Review and adjust | How can the person judge whether a plan was realistic and useful? How can Daybook tell whether its advice helped and improve what it suggests next time? | Daily close and weekly retrospective |

## Research and trial

1. **Map what happens now.** Trace the six [Daybook workflows](README.md) from setup through weekly review. Note where the agent already helps, where the user often has to correct it, and where a commitment can be lost between steps. Start with synthetic examples. Use private Daybook history for the trial if available and keep it local.
2. **Read by question.** Start with GTD for capture, next actions, waiting-for lists, and the weekly review. Compare its prioritisation advice with an explicit assessment of impact, consequences of delay, and capacity. Read existing agent skills for implementations and empirical work for evidence about the practices. For each candidate, record the source, evidence and its limits, and the Daybook decision it could change.
3. **Test a small set of changes.** Replay the same cases through today's workflow and a proposed version in Claude Code and Codex. Include a duplicate from email, a promise waiting on a teammate, an urgent low-impact request competing with a focus quest, an interrupted calendar block, a low-capacity week, and a quest with no next action. Pick one or two changes and try them for two weekly retrospective cycles.
4. **Decide what to adopt.** Check whether the changes made plans more realistic, reduced missed follow-ups or repeated carryover, and helped the user make meaningful progress on focus quests. Ask what advice was useful and how much effort the tracking and review took. Use existing Daybook records and short user feedback. Record what to keep, revise, or drop, with the evidence and affected files. Treat a short personal trial as evidence of local fit.

## Weekly retrospective

Use the existing weekly review as the place to examine the week, choose what to try next, and come back to it. Keep the review of commitments and next week's focus in the same conversation.

1. **Start with the plan the person accepted.** Preserve that baseline alongside Daybook's original proposal and any later changes. Record the outcomes that mattered, the promises made to others, and any capacity assumptions that explain the plan. Reuse the existing plan and event log where possible.
2. **Compare it with what happened.** Lead with meaningful progress and unexpected wins. Show what was finished, advanced, blocked, deliberately deferred or dropped, and what is still unknown. Flag promises that need renegotiating. Check whether reporting preserves the original plan when an action is dropped, and distinguish a missing update from a known outcome.
3. **Work out what to change together.** Ask what changed in the week and what the agent missed. Consider competing work, dependencies, interruptions, available energy, and personal circumstances the user chooses to share. A deliberate change of priorities can be a good decision. Review whether the plan helped the user make that decision and what support would have made the next step easier.
4. **Agree a small experiment.** The person might choose to make a task smaller, renegotiate a promise, or protect time for an outcome that keeps slipping. Daybook should propose what it can do differently, such as leaving space for interruptions, changing an estimate, or surfacing blockers before suggesting calendar blocks. Agree when to try each change and what would show it helped. Carry forward only the details needed to run and assess the experiment.
5. **Check the result next week.** Bring the experiment into the next morning plans where it applies and start the next retrospective by checking how it went. Keep, revise, or drop it with the user. Save durable personal guidance through the existing approval flow in private `learned/` files. When the same agent problem can be reproduced without personal data, use that example to improve the shared skill or its code.

For example, if an important proposal slipped after two urgent requests, first check whether the requests displaced it for good reason and whether anything moved on the proposal. The person could pick one visible milestone for next week. Daybook could offer a protected block with time left for unplanned work. At the next retrospective, check whether the milestone moved, whether commitments were protected, and whether the plan felt workable. Use completion rates as a prompt for that conversation.

## Existing skills to compare

These are candidate implementations from the Codex, Claude Code, and Hermes ecosystems. Review the source and dependencies before trying one. Use the same synthetic Daybook cases to compare what each skill captures, how it responds to a changed week, what it carries forward, and how much effort it asks of the user.

| Skill | Client | What to study for Daybook |
|---|---|---|
| [Weekly Review and Planning](https://github.com/NousResearch/hermes-agent/blob/main/skills/productivity/weekly-review-planning/SKILL.md) | Hermes, bundled | Review the past week and upcoming calendar together, reconcile promises and waiting items, and leave room in the plan. |
| [Weekly Retro](https://agentaccelerator.ai/skills/weekly-retro/) | Codex and Claude | Revisit last week's commitments and one meaningful outcome, then interview the user for context and agree what to change. Assess how well a single outcome fits work spread across several quests. |
| [Life OS](https://github.com/glodyfimpa/life-os) | Claude Code | Connect daily planning, energy, evening reflection, and weekly priorities. Compare its quick modes and chat-only option with Daybook's review burden. |
| [GTD + Zettelkasten](https://github.com/shinchit/gtd-zettelkasten) | Claude Code | Move items deliberately through the inbox, daily plan, carryover, and Someday list. |
| [Task Brief](https://github.com/arumaekawa/codex-skills/blob/main/skills/task-brief/SKILL.md) | Codex | Clarify the outcome, constraints, and what done looks like for substantial work. Compare with Daybook's capture rules. |
| [Chief of Staff](https://github.com/HartreeWorks/skill--chief-of-staff/blob/main/SKILL.md) | Claude Code workflow with Codex activity as an input | Feed last week's review and current key results into the next briefing so that previous decisions affect today's advice. |
| [Continuous Learning](https://github.com/ckorhonen/claude-skills/blob/main/skills/continuous-learning/SKILL.md) and [Hermes skill learning](https://hermes-agent.nousresearch.com/docs/user-guide/features/skills/) | Claude Code and Hermes, respectively | Turn repeated agent friction into reusable guidance. Compare how each handles evidence, approval and persistence with Daybook's private rules and Claude Code's skill-learning process. |

## Starting sources

- Use David Allen's workflow and review checklist to map capture through review and to identify steps worth testing. [Getting Things Done](https://gettingthingsdone.com/what-is-gtd/) · [Weekly Review checklist](https://gettingthingsdone.com/wp-content/uploads/2016/04/GTD-WeeklyReview.pdf)
- Use the time-management meta-analysis to find studies and assess which outcomes they measure. Use the original studies on urgency and the planning fallacy to frame comparisons for triage and estimates. [Aeon, Faber and Panaccio](https://doi.org/10.1371/journal.pone.0245066) · [Zhu, Yang and Hsee](https://doi.org/10.1093/jcr/ucy008) · [Buehler, Griffin and Ross](https://web.mit.edu/curhan/www/docs/Articles/biases/67_J_Personality_and_Social_Psychology_366%2C_1994.pdf)
- Use the attention residue study to frame a trial of how Daybook handles interruptions and resuming work. [Leroy](https://www.sciencedirect.com/science/article/pii/S0749597809000399)
- Use the debrief and progress-monitoring meta-analyses to design the retrospective and decide what to track. Use the self-compassion experiments to examine how to discuss setbacks constructively. Check how each study's setting and measures apply to personal planning with an agent. [Tannenbaum and Cerasoli](https://pubmed.ncbi.nlm.nih.gov/23516804/) · [Harkin and colleagues](https://pubmed.ncbi.nlm.nih.gov/26479070/) · [Breines and Chen](https://pubmed.ncbi.nlm.nih.gov/22645164/)

## How findings become guidance

| Finding | Where it goes |
|---|---|
| A practice people should understand and use themselves | The [Daybook manual](manual/README.md), with a worked example. |
| A change to one workflow | Its `.claude/skills/daybook-*/SKILL.md` and, if needed, the matching `.agents/skills/` description for routing. The Codex entry points already refer to the Claude workflow text. |
| A decision all Daybook skills need to make consistently | The [shared Daybook rules](../../.claude/skills/daybook-setup/references/rules.md). If the CLI makes the decision, put it in the code and verify it with a focused regression case. |
| A lasting preference for one person | Private Daybook `learned/` rules through the weekly retrospective. The next planning session uses the approved guidance, and a later retrospective checks whether it is still helping. |
| A durable repository-wide rule | `AGENTS.md`, which [CLAUDE.md](../../CLAUDE.md) already imports. Use `CLAUDE.md` for Claude-specific routing or changes to its existing skill-learning process. An example to evaluate is whether repeated friction should prompt a fixture and a shared rule update. |

The research is ready to inform implementation when each proposed change names the behaviour, the evidence and its limits, the trial result, and where the change belongs. The first deliverable after this plan is a short set of findings and proposed changes to review together.
