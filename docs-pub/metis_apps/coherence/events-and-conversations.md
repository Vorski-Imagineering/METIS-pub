# Coherence: Events & Conversations

The METIS-UI side of Coherence — where recorded conversations live before IRIS ever touches
them. For the publishing pipeline itself (drafts, cover images, approval, IRIS), see
the [IRIS documentation](iris/README.md) — starting with
[What IRIS does](iris/what-iris-does.md) and [How IRIS works](iris/how-iris-works.md).
For the RAG chatbot that answers questions from your
conversation content, see [CoCo Agent](coco-agent.md).

> This page assumes you can already find your way around the app (see
> [Getting started](../../web/app/getting-started.md) and
> [Focus](../../web/app/focus-and-scoping.md)) and have Coherence access.

---

## 1. Events

A Coherence **Event** is a holon — the same kind of thing as a person or an organisation, just
of the Coherence Conversation class — that acts as the container a Conversation belongs to.
It isn't a special model with its own fields for dates or locations; it's a Focus-able holon
you create like any other, with its own Journey for tracking the event itself (planning,
follow-up, etc.) separate from the conversations that happen under it.

**Who sees an event.** An event, its conversations and the people on it are seen by the
event's own team, by the team of the client or organisation it sits under, by the tenant's
team, and by platform staff. Anyone else with Coherence access sees none of it: another
client's host does not see your events in Events, Conversations, search or People. The
event's public page, once published, is unchanged. The same holds for asks.

**Creating an Event:**

Who can create one: anyone on the team of a holon whose kind holds events, beneath that
holon. A client's team creates its client's events; the tenant's team creates anywhere in
the tenant that holds events, including house events once the tenant is set up to hold
them; an event's own team creates nothing beneath it, since an event holds no events.
Platform staff create anywhere. If you are on no such team, **Add conversation event** is not offered.

1. From the **Events** tab, use **Add conversation event** (it may be under **More**).
2. Choose **where it belongs**: a house event of your tenant, or a client inside it (staff
   may also pick another event). Only places you can create in are offered.
3. Give it a **name** and optional **description**.
4. Optionally set a **responsible** user, a **follow-up date**, and an initial **comment**.

Each event has a **room**, where its conversations happen. The room's words (welcome,
consent, closing message, goodbye address) and its backgrounds are set on the event, not
on its conversation journeys: open the event's page and use **Set up the room** in its
**Janus Experience** section. See [Setting up your event's room](room-editor.md).

## 2. Conversations

A **Conversation** is the recorded-meeting record: participants, start/finish times, the
recording once captured, and everything IRIS generates from it. Every conversation belongs to
exactly one Event.

**There is no manual "create conversation" button.** Conversations are created automatically
when a scheduled meeting comes in through the cal.com booking webhook (below). If you need a
conversation, book it — you won't find a blank form to fill one in by hand.

Once a conversation exists, you manage it from:

- **List / Table / Kanban / Calendar views** — the usual ways to browse conversations, filter
  by journey/step, and see what's scheduled or in progress.
- **The conversation detail page** — participants, connected holons (the organisations/people
  it's associated with beyond participants), the transcript once available, and the whole IRIS
  publishing pipeline. This is where you'll spend most of your time once a conversation exists
  — see [Using IRIS](iris/using-iris.md) for the pipeline side of that page.

### Participants

The chips under the conversation title are its participants. **+ Add** opens a small form with
two ways to fill it:

- **Person** — search for someone METIS already knows.
- **…or create a new person** — type a full name for someone it doesn't. They are created and
  added to the conversation in one step; everything else about them (contact details,
  memberships) can be filled in later on their own page. If you'd rather record all of that up
  front, the **Full create form** link opens the normal Create Person page in a new tab.

If the transcript has speakers nobody has been matched to yet, the same form offers **Assign to
speaker**, so the person you just added is attributed in the transcript straight away.

Type a name METIS already has and the form stops to say so, with a link to who already holds it.
That is a warning, not a refusal: if it's the same person, find them in the search instead — a
second record splits their history. If it's genuinely someone else with the same name, **Create
anyway** proceeds. METIS never treats a name as proof of identity, because attributing a
recording to the wrong human is much harder to undo than a duplicate record.

Creating people is permission-gated: if you can't create people in METIS, the form offers only
the search.

### Materials and Resources

A conversation has two link fields for supporting material, and **which one you use decides
who can see it**:

| Field | Visibility | For |
|---|---|---|
| **Materials** | Private — CRM only | Agendas, working docs, drafts, internal recordings |
| **Resources** | Public — shows on the conversation's public page | Anything meant for readers |

Both work the same way. Open the Links editor, use **Add link** for each one, reorder with the
arrows, remove with ×. Each holds as many links as you need.

Give each link a **label**. It becomes the visible text, which matters here more than
anywhere: a Google Doc address is an opaque hash, so five unlabelled rows are five rows
nobody can tell apart. Leave a label blank and the address shows instead.

There is deliberately **no per-link privacy toggle** — visibility belongs to the field, not the
row. That is why there are two fields rather than one: a switch on every row would make "what
is public about this conversation" impossible to answer at a glance. If you are unsure where a
link belongs, put it in Materials; moving it to Resources later is a copy and a delete.

Limits: 20 links per field, labels up to 120 characters, addresses must start with `http://`
or `https://`, and the same address twice in one field is rejected.

### Sharing a conversation with its participants

Participants often want the recording or the transcript straight after the call, long before
IRIS publishes anything. **Share with participants**, under the Recording section of the
conversation page, gives them both without a METIS login and without publishing anything: the
conversation stays off the public site until IRIS publishes it.

- **Who may share:** anyone who may edit the conversation. Others don't see the section.
- **What each participant gets:** a personal link, emailed to them when METIS has their
  address, and listed on the conversation page with **Copy link** so you can send it another
  way (a participant without an address shows "no email address"). The link opens a **Your
  conversation** page with **Download transcript** (the same Markdown file as the conversation
  page's download) and, when the conversation has one, the recording to play or download.
- **How long it works:** 30 days from the moment you pressed Share. Once they are over, the
  section says so and offers **Share again**, which sends new links.
- **Stop sharing** makes every link stop working at once. Sharing again afterwards sends new
  links; the old ones stay dead. Someone you remove from the conversation loses their link at
  once.
- Pressing Share while the conversation is already shared sends nothing again.

Two things a link cannot take back. A link works for whoever holds it, so a forwarded link
works for the person it was forwarded to until it runs out or you stop sharing. And the
recording plays from its file address, which needs no login, as it does on the conversation
page; anyone who saved that address can still reach the recording after sharing stops.

The same actions are on the API: `GET`, `POST` and `DELETE`
`/api/coherence/conversations/{id}/share`, with a personal login token (see the live schema at
`/api/docs`).

## 3. The cal.com webhook

Each person in METIS has a personal cal.com webhook URL. Wiring it up is a one-time step per
person who takes bookings:

1. Open **Home › Settings** (`/settings/`), find the **Your Webhooks** section, and copy
   the **Coherence Conversation cal.com** URL shown there.
2. In your cal.com account, add that URL as a webhook destination (cal.com will send a test
   request to confirm it's reachable before saving).

Once wired up, cal.com sends METIS a webhook on each of the following, and Coherence reacts
automatically — no manual entry:

| cal.com event | What happens in METIS |
|---|---|
| Booking created | A new Conversation is created, matched participants are attached, and a note records the booking. |
| Booking rescheduled | The existing conversation's start/finish times are updated; a note records the change. |
| Booking cancelled | A note records the cancellation, then the conversation is deleted. |

The booking's video-call link determines which conversation **Journey** the new conversation
is placed on — cal.com event types are matched to Journeys by that link's slug. If a booking
doesn't match a known journey, no conversation is created; instead an error note is recorded
on your own person record, so you can see what needs fixing. It shows in the **Notes** panel
of your person page (`/person/<your number>/`), which appears when you may read notes in one
of the places you belong to; otherwise an editor of one of those places sees it there. Home ›
About does not show notes. Any booking attendee METIS can't match to an
existing Person is also flagged with an error note rather than silently dropped.

---

## Common gotchas

- **"I don't see a create-conversation button"** — expected; see §2. Book the meeting via
  cal.com instead.
- **A booking didn't create a conversation** — check the Notes panel of your person page
  (`/person/<your number>/`) for an error note; it's
  almost always an unmatched Journey (video-call link slug doesn't map to a configured
  Journey) or an unmatched attendee.
- **"Why can't I see this Event/Conversation?"** — a Focus or permissions matter, not a bug;
  see [Focus](../../web/app/focus-and-scoping.md) and
  [Access & permissions](../../core/access-and-permissions.md).
