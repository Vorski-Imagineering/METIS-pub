# Working with People & Orgs

The core CRM workflow: finding, adding, and tracking people and organisations. This pairs
with the concept references [Journeys](../../core/JOURNEY.md) and
[Holons and classes](holons-and-classes.md) — it's the "how do I actually do it" side.

Everything here is scoped by your current **Focus** — see
[Focus](../../web/app/focus-and-scoping.md) if a list looks emptier or fuller than you
expect.

---

## Finding a person or org

- The **People** and **Organisations** tabs under the place band open the list views for your
  current Focus.
- Lists have **filters** (including a "mine vs. all" style toggle and journey/step filters)
  and column controls; the filters you apply are reflected in the URL, so a filtered list is
  bookmarkable and shareable.
- **Search** (in the strip at the top) jumps straight to a specific person or holon by name.

**Who you see.** Staff see everyone. Anyone else sees themselves and the people on the
holons their own team roles reach: a camp lead their camp's people, a client's team its
client's people, someone with no team role only themselves. That holds for the People
list, its export and email copy, person pages and the person picker. A holon's own member
list still shows its members' names; a name you cannot open shows without a link. To add
someone you cannot see to a team, type their exact email address into the picker.

**Which memberships a list shows.** A person's Memberships (the People list's column, their
page, and the side panel's "Also in … other places") are the places they belong to: teams,
organisations, camps, gatherings. Records an app keeps for its own work, such as Outreach's
networks and lists, are not places: they show on that app's own screens, and in the
person's conversation panel, where the work is done, and they are left out of those
summaries for everyone, Outreach users included. A person who is only on such lists is
still a row in the People list, with an empty Memberships cell.

## Adding a person or org

Anyone signed in may create a plain organisation, edit its own details and add people to it
on steps that carry no rights. A **METIS
organisation** — one active in METIS — is private, and only its own team can see and edit
it; staff make an organisation a METIS organisation by changing its class (see
[Access & permissions](../../core/access-and-permissions.md)).

Use the add control on the relevant list to create a new person or organisation. When you're
**focused** on a holon, a new organisation you create is parented to that Focus (see
[Places → Creating things in a place](../../web/app/focus-and-scoping.md#creating-things-in-a-place)).

## The detail page

A person's or org's detail page shows its fields and sections. Which sections appear is
driven by the holon's **class** (see [Holons and classes](holons-and-classes.md)) — e.g.
Description, Links, People/Team, Additional fields, Events, Conversations, Children.

- **Inline editing** — fields you may edit are open in place and save as you change them,
  with **Saved** beside the field (see
  [Getting started](../../web/app/getting-started.md#editing-fields-save-as-they-change)).
- **Lists of people and holons** — clicking a row opens that person or holon. Where you can
  edit the row — its journey step, who is responsible, the follow-up date — a pencil appears
  on it; the pencil opens the editor and, beside it, the notes you share with them. If a row
  has no pencil, you do not have the rights to change that membership or relationship. The
  same rows appear on a person's own page for each of their memberships.
- **Additional fields** — custom structured fields configured on the class (including video
  embeds and photo slideshows). See [Additional fields](info-fields.md).
- **Several links in one field** — some link fields hold more than one address. A person's
  **Website** takes as many as you need: open the Contact editor, use **Add link** for each
  one, reorder with the arrows, and remove with ×. They render as separate links in the
  order you set.

  Some fields also give each link its own **label** — a Coherence conversation's
  **Materials** is one, because a document address like `docs.google.com/document/d/1a2b3c…`
  tells a reader nothing on its own. Where a label is offered, whatever you type becomes the
  link's visible text; leave it blank and the address shows instead. Which fields allow
  several links, and which of those take labels, is set on the class.

  A few limits: a field holds at most 20 links, labels up to 120 characters, and addresses
  must start with `http://` or `https://`. The same address twice in one field is rejected.

  Contact channels that identify a person — phone, LinkedIn, Telegram, WhatsApp, chat —
  deliberately hold exactly one value each, because duplicate detection, imports and the
  browser extension all match on them.
- **Several email addresses** — a person's **Email** takes as many addresses as they use,
  such as work and personal. Open the Contact editor and use **Add email** for each one;
  reorder with the arrows and remove with ×. The first address is the one messages go to
  and, for someone who signs in, their sign-in address. Every address identifies the
  person: duplicate checks, imports and the browser extension find them by any of them.
  An address another person already has is refused, with a link to that person.
  An older email value that can't be split into one address per row (for example
  `Ann <ann@example.org> bob@example.org`, or the same text twice) is shown whole, as one
  row with an error, and the Contact editor won't save until you rewrite it as one address
  per row or clear it. Nothing is rewritten unless you edit it.

## Journeys & Memberships in practice

A **Journey** is a progression track; a person's or org's position on one is shown on their
profile as the current **step**.

- Moving someone through steps updates their Membership (for people ↔ holon) or the
  holon relationship (for org ↔ org).
- Some steps carry meaning beyond display — a step can grant capabilities on the holon
  (team member, manage people, view private, manage logins), which is what makes someone an
  active team member and affects the places you can switch to and edit rights. See
  [Access and permissions](../../core/access-and-permissions.md).

For the model behind this (journeys, steps, memberships, relationships), see
[Journeys](../../core/JOURNEY.md).

## Kanban board view

Where a list offers a **kanban** view, each column is a journey step and each card is a
person or org at that step. Drag a card to another column to move it to that step — the same
as changing the step on the profile.

## Comments and @mentions

You can leave **notes/comments** on a person or org. Typing `@` in a note opens a search of
People and Holons; picking one inserts a mention that renders as a styled pill and links to
that record. Mentions are a first-class reference, not just text — they connect the note to
the person or holon mentioned.

A comment on a holon's page is about that holon. Name people in it with `@`, and write a note
about one person's journey from their row or the **Outreach** tab.

## Outreach

**Outreach** lists the people and organisations being followed up: on Home, the ones you are
responsible for, from every place; on a place, everyone on its lists. They come soonest date
first, under Overdue, Today, Coming up and No follow-up date. Each row reads like a row on Home › Today: the face (a person's round picture, an organisation's logo whole
in a tile), the name, an **Outreach** chip, the journey and its step in the journey's colour,
who is responsible, and the date (red when overdue). A row whose person or organisation is
followed up in several journeys shows the one with the soonest date. When someone wrote a
note there, the row has one more line, **Last note:** with its first words and how long ago;
METIS's own records (a step moved, a new responsible) never show on a row.

Click a row to open them beside the list. The panel leads with the one journey that put them
in your list: its step, next date and who is responsible, with the pencil to change them.
Under it, **N other relationships** counts all the others you may see, whatever the list
was filtered to, and names up to three (journey · step · place),
and **See all** opens their About page, which lists every one. The notes under it are that
journey's (an organisation's own notes show with them); the switch above them,
**<journey> | Everywhere**, shows every note about them, wherever it was written, whatever
the list was filtered to. A note you write goes to that journey unless you pick another in
**posting to**; one sent to another journey switches the notes to **Everywhere**, so you
see it.

## Relationships between holons

Organisations can be related to other holons (org-to-org, org-to-event, …), and, like
memberships, each relationship carries its own journey/step so you can track where it stands.

- **Related Organisations → Add relationship** links the holon to another **organisation**.
  The search offers organisations only.
- Events are connected from the **Events** section, with **Connect event**.
- The **New organisation** form can link the new organisation, as it is created, to an
  organisation or an event (the **Relationship → To** field).

Adding, editing, and removing relationships is a broad-editor action (see
[Access and permissions](../../core/access-and-permissions.md)).
