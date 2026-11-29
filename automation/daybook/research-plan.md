# Research plan for organising and tracking work

Use Daybook as the first place to test practices for capturing work, deciding what matters, and following through. This plan is for the people maintaining the organisation guide and the skills that put it into practice.

## Questions to answer

| Area | What to find out | Where to try it |
|---|---|---|
| Capture and clarify | What is enough information to make a note actionable? How do we tell a next action, a project outcome, a reference item, and an idea to revisit apart? | Setup and capture |
| Organise commitments | How do we keep ownership, dependencies, and promises visible across shared METIS work and private Daybook plans? What belongs in Audax, Outreach, Daybook, or the calendar? | Setup, capture, and weekly review |
| Choose priorities | How should strategic contribution, consequences of delay, commitments, and available capacity affect the choice? How should the choice change when a deadline competes with an important undated action? | Morning triage and weekly review |
| Do the work | When do focus blocks, limiting work in progress, or leaving a note before switching tasks help? How should we estimate time from similar work and adjust the plan after an interruption? | Morning triage and focus |
| Review and adjust | What does a daily close need to catch? What belongs in the weekly review of stalled quests, promises, deferred work, and progress toward outcomes? | Daily close and weekly review |

## Research and trial

1. **Map what happens now.** Trace the six [Daybook workflows](README.md) from setup through weekly review. Note where the agent already helps, where the user often has to correct it, and where a commitment can be lost between steps. Start with synthetic examples. Use private Daybook history for the trial if available and keep it local.
2. **Read by question.** Start with GTD for capture, next actions, waiting-for lists, and the weekly review. Compare its prioritisation advice with an explicit assessment of impact, consequences of delay, and capacity. Check empirical work on those choices, time estimates, and attention. For each candidate practice, record the source, type of evidence, limits, and the Daybook decision it could change. Mark practitioner advice and study findings as such.
3. **Test a small set of changes.** Replay the same cases through today's workflow and a proposed version in Claude Code and Codex. Include a duplicate from email, a promise waiting on a teammate, an urgent low-impact request competing with a focus quest, an interrupted calendar block, and a quest with no next action. Pick the one or two changes with the clearest expected benefit and try them for two weekly review cycles.
4. **Decide what to adopt.** Compare corrections to captured actions, missed follow-ups, repeat carryover, meaningful progress on focus quests, and time spent doing the planning and reviews. Use existing Daybook records where they cover the measure and brief user feedback where they do not. Record what to adopt, revise, or drop, with the evidence and affected files. Treat a short personal trial as evidence of local fit.

## Starting sources

- Use David Allen's workflow and review checklist to map capture through review and to identify steps worth testing. [Getting Things Done](https://gettingthingsdone.com/what-is-gtd/) · [Weekly Review checklist](https://gettingthingsdone.com/wp-content/uploads/2016/04/GTD-WeeklyReview.pdf)
- Use the time-management meta-analysis to find studies and assess which outcomes they measure. Use the original studies on urgency and the planning fallacy to frame comparisons for triage and estimates. [Aeon, Faber and Panaccio](https://doi.org/10.1371/journal.pone.0245066) · [Zhu, Yang and Hsee](https://doi.org/10.1093/jcr/ucy008) · [Buehler, Griffin and Ross](https://web.mit.edu/curhan/www/docs/Articles/biases/67_J_Personality_and_Social_Psychology_366%2C_1994.pdf)
- Use the attention residue study to frame a trial of how Daybook handles interruptions and resuming work. [Leroy](https://www.sciencedirect.com/science/article/pii/S0749597809000399)

## How findings become guidance

| Finding | Where it goes |
|---|---|
| A practice people should understand and use themselves | The [Daybook manual](manual/README.md), with a worked example. |
| A change to one workflow | Its `.claude/skills/daybook-*/SKILL.md` and, if needed, the matching `.agents/skills/` description for routing. The Codex entry points already refer to the Claude workflow text. |
| A decision all Daybook skills need to make consistently | The [shared Daybook rules](../../.claude/skills/daybook-setup/references/rules.md). If the CLI makes the decision, put it in the code and verify it with a focused regression case. |
| A lasting preference for one person | Private Daybook `learned/` rules through the weekly review. |
| A durable repository-wide rule | `AGENTS.md`, which [CLAUDE.md](../../CLAUDE.md) already imports. Use `CLAUDE.md` for Claude-specific routing or changes to its existing skill-learning process. An example to evaluate is whether repeated friction should prompt a fixture and a shared rule update. |

The research is ready to inform implementation when each proposed change names the behaviour, the evidence and its limits, the trial result, and where the change belongs. The first deliverable after this plan is a short set of findings and proposed changes to review together.
