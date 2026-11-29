# Daybook manual

How Daybook works, for anyone who uses it or wants to know what it does. It covers the daily
rhythm, what to say, how work and promises are organised in METIS, how it learns, and what
stays private. For the commands and code behind it, see the
[technical README](../README.md).

Daybook is a work agent you talk to. It plans your day, keeps track of what you and the people
around you have promised, and shows you the progress you made. You speak to Claude or Codex,
the agent updates METIS, and METIS shows the record.

| Part | What it does |
|---|---|
| **You talk: Claude or Codex** | Every change goes through conversation. You don't fill in forms: the agent proposes, you correct, and it records. |
| **The record: METIS** | Your projects, actions, the people on them and every update. METIS pages show it on any device. |
| **Your time: calendar and Daybook folder** | Focus blocks go in your calendar. Your plan, diary and energy notes stay in a private folder on your computer. |

Daybook is built for motivation, not bookkeeping. The point of each day is to end it seeing
what moved.

## The idea

Most task systems fail the same way: everything gets a date, dates slip, and the list turns
into a wall of red "overdue". Daybook works differently in three ways:

- **Real dates only.** An action gets a date only when something outside you sets one: a
  deadline, or the day to chase someone. Everything else stays undated, so it can never be
  overdue.
- **Priority is chosen daily.** There are no priority labels on every item. Each morning the
  agent proposes what fits today, and you decide. Your choices teach it.
- **Promises are tracked both ways.** What you promised others, and what others promised you,
  are recorded with the person attached, so nothing you're waiting on gets lost.

## A day with it

There are three moments in the day, each a short conversation. Between them you work, and you
can add things at any time.

### Morning: plan the day

Say *"Plan my day."* It takes about 15 minutes.

1. The agent checks your free time in the calendar.
2. It proposes **today**, **not today**, and a short count of what else is open, with the
   reason for each item.
3. You comment: drop this, add that, swap these. When you drop something, say why in a few
   words.
4. It agrees focus blocks with you and puts them in your calendar, each linked to its actions.

### Through the day: work through it

Say *"Start."*

1. The agent shows one action: what it is, who's involved, where it came from, and the link.
2. You say what happened: done, waiting on someone, not today, drop it, or a progress note.
3. It records that in METIS and shows the next one, with a short progress line such as
   "4 of 7 done".
4. Say *"stop"* at any time, and *"start"* again to carry on.

### End of day: close the day

Say *"Close the day."* It takes about 10 minutes.

1. It shows what got done, starting with wins outside the plan.
2. It lists what carries over and which promises are at risk, and drafts a short update for
   anyone you've let down. Nothing is sent without your OK.
3. You give your energy (1–5), a rating for the day (1–5), and a line about how it went.
4. It suggests one to three learnings, and you keep the ones that ring true.

### At any time: capture

*"Add this email as an action."* *"Mark said he'd send the budget by Friday."* The agent shows
you the action in one line, and saves it when you say yes.

### Once a week: review the week

Say *"Weekly review."* It takes about 20 minutes.

1. It shows what got done in the last seven days, then the numbers: plan hit rate, how well
   estimates held, energy and day ratings, and why things were dropped.
2. It proposes up to three changes to its rules, each with the evidence and the rule's full new
   text. Nothing changes without your yes.
3. It proposes two or three focus quests for next week, and writes them in your private week
   file when you agree. Focus is your own view, so it isn't stored on the shared quests.
4. If you like, it drafts a short update for each person you work with: what moved together,
   what you owe them and what you're waiting on. Nothing is sent without your OK.

### Once: set up

*"Set me up."* The agent interviews you about your projects, the people in each and the
promises in flight. Then it walks through your notebooks with you, so every live item is in
METIS exactly once.

## What to say

Plain language works. These are the kinds of phrases each skill listens for.

| To do this | Say something like | Skill |
|---|---|---|
| Get set up | "Set me up", "interview me about my projects" | `daybook-setup` |
| Plan a new project | "Let's make a plan for…", "map out this project", "turn this into quests and actions" | `metis-plan` |
| Add one thing | "Add this as an action", "remind me to…", "I promised Ana…", "Mark said he'd…" | `daybook-capture` |
| Plan the day | "Plan my day", "morning triage", "what should I work on" | `daybook-morning` |
| Work the list | "Start", "next", "what's next" | `daybook-focus` |
| Record an outcome | "Done", "sent it", "waiting on Ana till Thursday", "not today", "drop it" | `daybook-focus` |
| End the day | "Close the day", "end of day", "how did today go" | `daybook-close` |
| Review the week | "Weekly review", "how did my week go", "pick my focus quests" | `daybook-weekly` |

In Codex the same skills are called with a dollar sign: `$daybook-morning`, `$daybook-focus`,
and so on.

## How work is organised

Daybook uses Audax, the METIS app for quests and actions. You can open any of it in METIS, but
you rarely need to edit anything there.

| Thing | What it is | Rule of thumb |
|---|---|---|
| **Quest** | A project with an outcome, held by your organisation | Make one when an idea has a clear outcome or three or more actions |
| **Inbox** | A quest for loose items and early ideas | New captures land here when they don't belong to a project yet |
| **Action** | One piece of work, named as its next step | "Send the draft to Ana", not "Draft" |
| **Stage** | To do, Waiting, Done or Retired | Waiting means someone else has the ball |
| **People** | Anyone linked to an action: *Involved*, *Waiting on them* or *Promised to them* | They don't need a METIS login |
| **Commitment** | A tick on an action you promised to someone | Commitments come first in the morning |
| **Focus** | A tick on two or three quests for the week | Your big priority call, made once a week |
| **Due date** | A real deadline, or the day to chase | Never a wish. Deferring never moves it. |

### How the morning orders things

Until it has learned your habits, the agent proposes work in this order, and fits what it can
into your free time:

1. Commitments that are overdue or due today
2. Other work that's overdue or due today
3. Other commitments
4. Promises to chase today (10 minutes each)
5. Work on this week's focus quests
6. Everything else

## Promises

A promise is an action with a person linked to it. Over time, each person's page in METIS
becomes the record of your work together.

| | Someone promised you | You promised someone |
|---|---|---|
| **You say** | "Mark said he'd send the venue budget by Friday." | "I promised Ana the slides before her board meeting on Wednesday." |
| **Action** | Mark: send the venue budget | Send Ana the slides |
| **Stage or marker** | Waiting | Commitment ticked |
| **Responsible** | You, as the one who chases | You |
| **The person** | Mark, linked at *Waiting on them* | Ana, linked at *Promised to them* |
| **Due date** | Friday: the day to chase | Wednesday: a real deadline |

If a promise you made slips, the day close drafts a short, honest update for you to send.
Keeping people informed is part of keeping your word.

## How it learns

At first it will be wrong about how you choose, how long things take, and when you work best.
It gets better from each day, and it only changes its rules when you say yes.

| Step | When | What happens |
|---|---|---|
| **Record** | All day | Every step logs what happened: proposed, chosen, dropped and why, started, finished, minutes taken. |
| **Notice** | Day close | It suggests one to three learnings, such as "writing ran 1.4× the estimate". |
| **Decide** | Weekly review | It proposes rule changes with the evidence behind them. You say yes or no. |
| **Prune** | Monthly | Rules that no longer hold are retired. |

The rules are short, readable files in your Daybook folder, such as `learned/how-i-choose.md`.
Edit them by hand whenever you like.

| Number | What it tells you |
|---|---|
| **Done today** | The progress you made, and the first number it shows you |
| **Plan hit rate** | Done ÷ planned. A low number means the plans are too big, not that you failed. |
| **Estimate ratio** | Actual time ÷ estimated time |
| **Triage agreement** | How much of the proposal you kept. Rising means it's learning how you work. |
| **Day rating** | Your own 1–5, and the check on all the rest |

## What's private

| Where | What | Who sees it |
|---|---|---|
| **METIS** | Quests, actions, people links, notes on the work | You and your organisation's team, as METIS permissions allow |
| **Calendar** | Focus blocks | Whoever can see your calendar |
| **Daybook folder** | Today's plan, energy, diary, learnings, the event log, your rules | Only you. It lives on your computer, at `~/Documents/Daybook` by default. |

What the agent learns about other people, such as who tends to need chasing, stays in your
private folder. It never goes into METIS.

## Getting started

!!! note "Before you start"
    You need a METIS login, the shared METIS API secret from your METIS admin, and this
    repository open in Claude Code or Codex. A connected calendar is recommended.

1. **Set up METIS API access.** Put your login and the API secret in a `.env` file in this
   repository, as the [METIS API guide](../../metis/README.md) describes, then check that
   they're there:
   ```bash
   python3 scripts/metis_api.py credentials
   ```
2. **Connect your calendar** in Claude's connector settings, and Gmail too if you want to
   capture from email. Without a calendar, focus blocks go in your day file instead.
3. **Say "Set me up."** The agent finds or creates your organisation and Inbox, then
   interviews you.
4. **Next morning, say "Plan my day."**

## Questions

**Do the people I track need a METIS account?**
No. Anyone can be added as a Person in METIS and linked to an action. Only you, as the one
responsible, need a login.

**What if I add the same thing twice?**
Daybook recognises an action by its name in the same quest, or by the email or message it came
from. It tells you the action already exists and adds any details that were missing. If the
old one is already done, it asks whether this is new work.

**What if something fails halfway, or times out?**
Ask again with the same request. Capture is safe to repeat: it fills in only what's missing.

**I said "not today". Did that change the due date?**
No. Deferring only changes today's plan. A date changes only when you give a new real
deadline or chase date.

**Can I replan in the middle of the day?**
Yes. Ask to replan and the agent proposes again. Items you've already ticked stay ticked.

**Can my team see my diary or energy notes?**
No. Those stay in your private Daybook folder. Your team sees the work in METIS: the actions,
the notes on them, and who is linked.

**Will my outreach follow-ups show up in the day?**
Not yet. For now, Daybook plans Audax actions only. Planning outreach, conversations and
other METIS work together is the next step.

## Coming next

| What | Status |
|---|---|
| Setup, capture, morning, focus, day close, weekly review and collaborator update drafts | Available |
| Today's plan kept in METIS, pointing at actions, outreach and conversations alike, with Today and Progress screens | Proposed in [METIS-pub#902](https://github.com/Vorski-Imagineering/METIS-pub/issues/902) |
| Midday review, waiting-on review, email and meeting sweeps | Next |
| "@metis add …" from any Telegram chat | Later |
| WhatsApp capture | Being investigated |
