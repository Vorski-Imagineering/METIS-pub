# Personal tracking agent

Draft for review · 28 November 2026

## What a successful Monday looks like

By Monday, 30 November, Victor can put his notebooks down. Every active project, action, to-do, and promise he tracks has a home in METIS, including commitments he is waiting on. He can start the day with a realistic plan, see his progress as things change, and finish the day knowing what moved and what still needs attention.

The setup interview ends with a reconciliation. Walk through the notebooks and other active lists with Victor, check that each live commitment has been captured once, and agree on the next step where one is unclear. Try the full cycle on real work. Capture a new commitment by speaking, plan a focus block, record a change at midday, and close the day with a review of progress and outstanding promises.

## What each part does

| Part | Role |
| --- | --- |
| Claude or Codex | The conversational interface. Proposes a plan, takes corrections by voice or text, and applies requested changes. Shared skills in this repository give both clients the same workflow. Each person uses their own accounts and permissions. |
| METIS | The durable record for projects, actions, people, commitments, and daily progress. Its dashboards show the work and link back to the underlying records. |
| Lattice and the pilot view | Use what is ready in Lattice. If it leaves a gap on Monday, show a lightweight progress view here using the same METIS records and linked calendar blocks. The view can refresh as the agent updates the records. |
| Google Calendar | Holds the actual focus blocks and existing appointments. Each focus block lists the work and links to its METIS actions. |
| Gmail, Fathom, and chat | Supply context and commitments to review. Where possible, each accepted action links back to its source. |

## How the work is organized

Create **Vorski Imagineering** as the pilot holon, with Victor as its only member. Give it an **Inbox Quest** for unfiled actions and early ideas. Create a Quest once a project has a clear outcome or several actions. Move the original action into its Quest when the idea grows so its history follows it. Use Missions for distinct workstreams within a Quest.

An action has one person responsible for moving it forward and can involve several collaborators. If Ana promised the figures, Victor can own the follow-up while Ana is named as the person who made the promise. Track the promised date, the next check-in, and the calendar block as distinct things. For the pilot, use the existing **Waiting** stage and name the person in the action. A later association should let people appear on several actions across Quests without granting access to those records. [Audax Quests and Actions](../../docs-pub/metis_apps/audax/quests-and-missions.md) · [METIS permissions](../../docs-pub/core/access-and-permissions.md)

Each Quest should have an outcome that explains what its work advances. The daily review should show which outcomes moved forward and how Victor felt about the day. Once there is enough history, show how today compares with his own recent days. Include meaningful progress, commitments kept, and the short reflection alongside completed actions.

## Skills and daily rhythm

| Skill | What it does |
| --- | --- |
| Setup interview | Elicit current projects, core collaborators, promises in both directions, and working preferences. Propose the initial Quests and actions. Resolve uncertain person matches and reconcile the result against the sources Victor uses today. |
| Capture and sweep | Take a spoken instruction, selected email, or selected chat message. Propose actions from a recent email sweep. Check for duplicates and save confirmed commitments with their source. |
| Morning triage | Review open work, upcoming promises, and calendar availability. Propose a ranked plan that fits the day, including work to defer. Once confirmed, put concentrated work blocks in Calendar. Keep the plan date separate from the actual due dates. |
| Focus | “Start” opens the first action. Victor can direct the next step, mark progress, defer it, or move on in conversation. |
| Midday review | Check urgent arrivals, slipping commitments, and changes in energy or availability. Revise the remaining plan and its focus blocks. |
| Day close | Record wins and progress toward goals, decide what rolls forward, and capture a short private reflection. Draft updates for promises at risk. Midday or close can also bring in proposed commitments from recent meetings. |
| Weekly collaborator update | Draft one update per core collaborator, covering shared progress, promises, and next steps. Victor decides when to send. |

## Dashboard screens

| Screen | What it should show |
| --- | --- |
| **Today** | Ranked commitments, focus blocks, progress against the morning plan, goals advanced, and intentionally deferred work. This is the pilot's primary view. |
| **Focus** | One action at a time with its next step, context, people, and source. Start with the existing Action detail page. |
| **My Actions and Inbox** | Newly captured work and an overview of overdue, upcoming, and unplanned actions. Build on the existing personal worklist. |
| **Quests** | Project outcomes, progress, and next steps. Reuse the existing portfolio, stage board, and Quest detail. |
| **People and Waiting On** | Actions shared with each collaborator, promises in both directions, and upcoming or overdue check-ins across Quests. |
| **Review** | What moved forward, what carried over, and how the day felt compared with recent days. Start as part of Today. |

## METIS API fit

On 28 November, authenticated reads confirmed the live worklist, Quest portfolio, action lifecycle, and creation options under an existing holder and Quest. The write contracts were checked in the live schema. The new Vorski Imagineering workspace still needs the same access check when it is set up.

| Capability | What is available and what the design needs |
| --- | --- |
| Core work tracking | The API covers reading, creating, moving, and updating Quests and Actions, subject to holder and team permissions. It supports stages, a responsible person, due dates, source links, comments, and history. The grouped action list caps results at 100. Use paged inventory reads by parent if needed to reconcile the full pilot backlog. |
| Several people on one action | METIS can associate multiple people with a holon that offers a suitable person journey. The sampled Quest offered one. The sampled Action and its class did not. Use names on the action in the pilot and validate a structured association before building the cross-Quest people view. |
| A saved daily plan | The grouped list returns a triage priority. The live action, class, and update contracts and sampled payloads did not show a priority write or a dated, ranked personal plan. The pilot needs one saved copy of the agreed daily order and review, ideally as a private daily record in METIS. A dated note on the Inbox Quest is a candidate to check if a dedicated record is still in progress. |

[Live METIS OpenAPI schema](https://app.the-gathering.earth/api/v1/openapi.json) · [METIS API playbook](../../docs-pub/api/v1-PLAYBOOK.md)

## Access and sequence

- **For Monday:** Confirm Audax access and edit rights on Vorski Imagineering, the lists to reconcile, and the calendar used for focus blocks. Reuse existing Person records for core collaborators. Creating a new directory Person through the API requires global edit access.
- **Gmail and Calendar:** Read the selected inbox and calendar availability. Write focus blocks on the chosen calendar after Victor confirms the plan. Use Gmail drafts for collaborator or missed-commitment updates.
- **Fathom:** Read only the meetings in scope and propose actions or waiting-on commitments for review. Keep the share link with each proposal. If filing a transcript as a note, put the share link first and preserve the transcript verbatim. [Fathom meeting API](https://developers.fathom.ai/api-reference/meetings/list-meetings) · [Transcript API](https://developers.fathom.ai/api-reference/recordings/get-transcript)
- **Chat capture:** Start with a Telegram guest bot invoked on a selected message in a supported chat. A full Telegram agent is a later phase. Start WhatsApp with a manually shared message. In-chat capture from existing personal WhatsApp chats still needs validation. [Telegram Guest Mode](https://core.telegram.org/api/bots/guest-mode) · [WhatsApp Business Platform](https://developers.facebook.com/documentation/business-messaging/whatsapp/overview)

After the initial reconciliation and one full day, review whether Victor trusted the inventory, whether the progress view helped him feel momentum, and where he still reached for a notebook. Use that review to decide what Today and People and Waiting On need next.
