# Access & Permissions: Who Can See and Do What

This page explains access in everyday terms: what you can see, what you can change, why
something is missing or refused, and who to ask. For the full rules and the admin setup,
see [Permissions and roles](PERMISSIONS.md).

---

## The short version

- **You can see almost every holon.** Once you are signed in you can read holons and
  relationships, except a few private kinds of holon (below) and internal notes. People you
  see through your teams.
- **You can change what your team owns.** If you are on the team of a holon, you can edit
  that holon and everything inside it.
- **Apps are opened one by one.** Coherence, The Gathering, Outreach, Audax and Invitations
  each need you to be added to that app.
- **Access is given by an administrator.** There is no "request access" button; you ask a
  person.

---

## Three things decide what you can do

### 1. Which apps you can open

Each app has its own list of people who may use it. If you are not on the list, the app
has no tabs under your place band, and opening one of its pages tells you that your account
is not in the group for that app.

| App | Opens for |
|---|---|
| METIS (people, holons, relationships) | Everyone who is signed in |
| Coherence | People added to Coherence |
| The Gathering | People added to The Gathering |
| Outreach | People added to Outreach |
| Audax | People added to Audax |
| Invitations | People added to Invitations |

Nobody gets an app automatically, administrators included. Being able to open an app is a
door, not a permission: what you can change inside it still depends on your team rights.

**Home › Settings** has an **App access** section showing which apps you have.

### 2. Which holons you are on the team of

Most editing rights come from being on a holon's team. You are on the team when you are
one of its people **and** you sit at a step of its journey that carries team rights (for
example *Member* or *Active*; earlier steps such as *Invited* usually carry none).

A step can carry up to four rights. In practice the first three are almost always given
together:

| Right | What it lets you do |
|---|---|
| **Team member** | Edit the holon's details, pictures and info fields. Add, move and remove its people. Add and edit its relationships. Create holons inside it. Read and write its notes. See it even if it is private |
| **Manage people** | Edit the profile of anyone who belongs to the holon |
| **View private** | See a private holon without being able to change it. It also lets you edit the people with no login in it |
| **Manage logins** | Create a login or reset a password for people in the holon. Rarely given |

**Rights flow downward, never upward or sideways.**

- *Downward:* on the team of a gathering, you can also edit its camps and the experiences
  inside those camps.
- *Not upward:* on the team of one camp, you cannot edit the gathering it belongs to, or
  the other camps.
- *Not sideways:* if your holon is **linked** to a holon (a relationship), you can edit the
  link itself, but not the other holon, and you cannot add people to it.

**Organisations are the exception.** Anyone signed in may create a plain **organisation**,
edit its own details, link to it, and add, move and remove its people on steps that carry no
rights: most organisations are records found on the web, with nobody active in METIS behind
them. Its own notes and settings come with it. What is attached to it stays with the teams
it belongs to: its journeys, a step that gives rights, the holons inside it, and other teams'
existing links with it and their notes. A **METIS organisation** is one active
in METIS: it is private, and only its own team can see and edit it. Staff make an
organisation a METIS organisation by changing its class.

### 3. Whether you are a global editor

A small number of people are **global editors**. They can edit every holon and person,
see private holons, and manage journeys. Only full administrators can delete holons or
people.

---

## Who sees and edits what

One kind of user in each column, one kind of record in each row. *Staff* can see and edit
everything; global editors (below) are left out because that group is being retired. A
camp's team holds *Team member* and *Manage people* on the camp; an experience facilitator
holds *Team member* on one experience inside it.

<!-- access-table:start -->
| | **Staff** | **A camp's team** | **An experience facilitator** | **A login on no team** |
|---|---|---|---|---|
| **A plain organisation** | see, edit | see, edit | see, edit | see, edit |
| **A METIS organisation (not yours)** | see, edit | — | — | — |
| **The camp** | see, edit | see, edit | see | see |
| **A person with a login, in the camp** | see, edit | see, edit | — | — |
| **A person with no login, in the camp** | see, edit | see, edit | — | — |
| **A person with no login, in the facilitator's experience** | see, edit | see, edit | see, edit | — |
| **A person with no login, only on an Outreach list** | see, edit | — | — | — |
| **A person with no login, in nothing** | see, edit | — | — | — |
| **Yourself** | see, edit | see, edit | see, edit | see, edit |
<!-- access-table:end -->

**People with no login are records; people with a login are in METIS.** Anyone who can see
a person with no login can also edit them: you see the people of the holons your team rights
reach (and those of any holon inside them). A person with a login is edited only by
themselves, staff and the teams that manage them (*Manage people*). Taking someone out of
METIS is deleting their login, which makes them a record again.

This table is checked against the code by an automated test, so it changes when the rules
do.

---

## What you can do, by task

| I want to… | You can if… |
|---|---|
| Look at a holon | You are signed in, and the holon is not a private kind |
| Look at a person | It is you; or the person belongs to a holon your team rights reach (*Team member* or *View private*, there or above), or takes part in a conversation on a holon your team rights reach; staff and global editors see everyone |
| Read or write a holon's notes | You are on that holon's team (or the team of a holon above it). A plain organisation: anyone signed in, except the notes and moves on another team's link with it, which no feed, list, History or panel shows you unless you are responsible for that link (the conversation list still shows the link's name, journey and step) |
| Connect, see or revoke a holon's Telegram chats, or move a chat to another holon | You are on that holon's team, or the team of a holon above it, a plain organisation included. Moving a chat needs the team of the holon it is on now, too |
| Edit a holon | You are on its team, or the team of a holon above it. A plain organisation's own details: anyone signed in. A METIS organisation: its own team only (it is private) |
| Add someone to a holon, move them along its journey, or remove them | You are on that holon's team, or the team of a holon above it. A plain organisation: anyone signed in, on steps that carry no rights; a step that gives rights (Team member, Manage people, View private, Manage logins) stays its team's. A METIS organisation: its own team only |
| Add a new person | You are on the team of any holon, with the *Manage people* right |
| Edit a person's profile | It is your own profile; or the person has no login and you can see them; or the person belongs to a holon where you have *Manage people* (or one inside it) |
| Link two holons | You can edit either of the two holons, so anyone signed in may link to a plain organisation. A METIS organisation: its own team only |
| Change, delete or read the notes of an existing link | You are on the team of either of the two holons. Adding a link where one already exists changes it, so that needs the same. A plain organisation's links stay with the teams on them |
| Create a holon inside another | You are on the team of the holon it goes inside, and that kind of holon is allowed there. This holds for a plain organisation too: editing it does not let you create inside it |
| Create a holon at the top level | A plain organisation: anyone signed in. Any other kind: global editors only |
| Change a holon's publishing settings or connected publishing accounts | You are on that holon's team, or the team of a holon above it, a plain organisation included |
| Move a holon under another parent | You are on its team (or the team of a holon above it) and can create that kind of holon under the new parent, which you must be able to see. Being able to edit a plain organisation is not enough |
| Name who is responsible when creating or moving something beneath a holon | That person must be on that holon's team, or the team of a holon above it. Being able to edit a plain organisation is not enough |
| Point an invitation page at a journey whose sign-up step gives rights | On a plain organisation, only its team |
| Add or remove a holon's journeys | You are on that holon's team, or the team of a holon above it. A plain organisation too: its journeys stay its team's |
| Change a journey's steps | Global editors. A team may edit a journey only when their holon is the only one using it |
| Import a CSV file | People added to the importers list |
| Delete a holon or a person | Full administrators only |
| Give someone access | Administrators only |

---

## Private holons

A few kinds of holon are private: Outreach networks and Outreach lists, which hold who
someone knows and who they are approaching. If you are not on the team of a private holon
(and have not been given *View private*), it does not show up in search, lists or
suggestions, and its page refuses to open.

Sharing an Outreach list with someone gives them that list only, not the network above it.

---

## Why can't I…?

**…see an app's tab?**
Either you have not been added to that app, or the place you are in has nothing of that
kind in it. Open another place first, from Home's **Places** or the globe for **All** (see
[Places](../web/app/focus-and-scoping.md)); if the app is still missing, ask an
administrator to add you to it.

**…edit a holon I can open?**
Seeing is not the same as editing. You are not on that holon's team, or you are on the team
but at a step that carries no rights yet. The message names the holon: *"You need access to
… to change this — ask someone on its team."*

**…add people to an organisation my event works with?**
You can, if it is a plain organisation: anyone signed in may edit one, create one and add
people to it. If it is a **METIS organisation**, it is private and only its own team can
see and edit it; ask someone on its team to add you.

**…edit a person I just added?**
You can edit a person only while they belong to a holon you manage. If you created them
without adding them to one of your holons, add them to one, or ask a global editor.

**…see a holon a colleague can see?**
It is probably a private kind, and they are on its team.

**…find the notes on a holon?**
Notes are a team's internal record. They show only to that holon's team.

**…delete something?**
Only full administrators delete. Ask one. Something with other records
directly beneath it (a quest with missions, a mission with actions) cannot be
deleted until those are deleted or moved; the refusal says how many of each
kind are still there. The admin site refuses it too, listing them.

---

## Getting access

Ask an administrator, and say which of these you need:

- **An app** ("add me to Coherence").
- **A holon's team** ("put me on the team of this camp"). An administrator, or anyone
  already on that team, can add you; the step you are placed at decides your rights.
- **Wider editing rights**, if your work spans many holons that are not inside one another.

Anyone on a holon's team can open its configuration page (its **Settings** tab) and look at the
**Access** section, which lists who holds which right on that holon and where it comes from.
