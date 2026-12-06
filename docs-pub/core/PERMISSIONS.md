# Permissions

## Overview

Access control in METIS has five layers:

1. **Django built-ins** — `is_superuser` and `is_staff` grant global edit access. Some
   module-specific features, such as Coherence, still require their own group unless noted
   below.
2. **Trusted broad editors** — users in the `trusted_editors` group get broad non-admin
   editing access.
3. **App access** — each app (Coherence, The Gathering, Outreach, Audax, Invitations) opens
   only for users in that app's group. Nobody is included automatically: not superusers,
   not staff, not `trusted_editors`.
4. **Config-flag roles** — semantic roles declared as flags on a `JourneyStep`'s
   configuration (see [Config flags](#config-flags) below).
5. **Object ownership** — a person can always edit their own record.

Throughout this document, **global edit access** means the user is a superuser, is staff,
or belongs to `trusted_editors`.

---

## The rule

**You can read anything that is not private. You can change a holon's things if you can
edit that holon.**

Everything below is that rule applied to a particular screen. If a page shows you
something, the question of whether you may change it has one answer: can you edit the
holon it belongs to? A membership belongs to its holon, a relationship to either of its
two ends, a journey to the single holon that carries it. There is no separate "but only
if the holon is private" branch anywhere — that was a rule of its own for a while, and it
meant a scoped team could see a thing on their own screen and be refused when they moved
it.

Two things are deliberately **not** covered by the rule:

- **Notes.** A holon's notes and activity are its internal record, so reading them asks
  for *edit* access, not view access — whether or not the holon's class is private.
- **CSV import.** Bulk import has its own group, `csv_importers`, because it writes far
  more than the screen it is launched from — and being able to edit one holon is not a
  reason to be able to load rows into many.

---

## Groups

Seven groups control access. An administrator assigns users to them in the admin. To see who is in a group, filter the admin's user list by group; filtering by last login shows who has never signed in.

| Group | Grants |
|---|---|
| `trusted_editors` | Broad non-admin edit access across the application (global edit access). |
| `csv_importers` | Permission to run CSV imports. |
| `coherence_users` | Access to the Coherence app (conversations, transcripts, journeys). |
| `gathering_users` | Access to The Gathering app. |
| `outreach_users` | Access to the Outreach app. |
| `audax_users` | Access to the Audax app. |
| `invitations_users` | Access to the Invitations app. |

The five app groups open a door and grant no editing: what a user may change inside an app
is decided by the rules below.

---

## Config flags

Some permissions are configured by setting flags in the `config` of a `JourneyStep`,
rather than by group membership.

### The capabilities

A membership resting at a step is granted whatever capabilities that step carries. There
are four, and they are independent — you can give someone any one without the others:

| Capability | What it grants |
|---|---|
| **Team member** | Act on the holon: edit its fields, info fields, logo and media; create child holons; read its notes; add, move and remove the people on it; appear on its team roster. A team member can always **see** the holon, even when its class is private |
| **Manage people** | Edit the Person records of people who belong to the holon, or to any holon beneath it. A person with no login is also editable by anyone who can see them |
| **View private** | See holons whose class marks its composition private, without being able to act on them. Seeing their people also lets you edit those with no login |
| **Manage logins** | Create the login of a person who belongs to the holon, or to any holon beneath it, and email them a set-password link. Reached from the person's Settings tab — see below |

**Team member** used to be two separate ticks, *Edit content* and *Manage team*. In
practice they were always given together, and code that asked for one where it meant the
other caused people to be offered choices the save then refused, so they are now one.

**All four reach holons underneath.** A capability granted on a gathering applies to its
camps, and to the experiences under those. It never works the other way: standing on a camp
gives you nothing on the gathering above it.

Three of these four replaced a single flag, `team-active`, which granted everything at
once — a camp leader who should manage their camp's schedule necessarily also got edit
rights on every person in the camp. Existing team steps were migrated to carry those, and
only those: **manage logins** was never part of `team-active`, and no step carries it until
someone ticks it. So nobody's access changed, except in one approved way: **manage
people** now reaches people who belong only to holons *beneath* the one it was granted
on, where before it stopped at the exact holon.

**Setting it:** capabilities are granted on the journey's **Configuration** (the gear on
the journey page, or **Change in Configuration** in a step's flags), in the table of steps
against capabilities and **Public**, or in the Django admin. Only staff who may change
journey steps — the same people as in the admin — can switch them; each switch first says
how many people it affects today and changes nothing until confirmed. Everyone else who
may open the Configuration sees the table read-only. A switch that does nothing on that
kind of journey (a capability on a journey for organisations, say) is striped and cannot
be turned on. Every change is recorded with who made it and when, in the Configuration's
**Change history**: which switch changed, not whether it went on or off. The journey page
shows every capability on the open step, including the ones that are off (a conversation
journey's step editor shows only the ones set). Changing a switch leaves everything else
on the step — its colours in particular — untouched.

**Who holds what:** a holon's admin page links to a read-only list of every person with a
capability on it, the membership granting it, and whether it came from the holon itself or
from an ancestor.

### `private_memberships` (on a holon class)

Set in a **holon class's** `config`, not a journey step's. It marks that class's
composition private: who belongs to a holon of this class, and the workflow they are in,
are readable only by someone who holds **view private** on that holon (or a global
editor). Everyone else gets a 403 on the holon's page and on its Team panel, and the
holon does not appear in search results or listings.

```json
{"private_memberships": true}
```

**Turning it off** takes the JSON boolean `false`, and only that. Unlike a
capability — where anything but boolean `true` reads as unset — this flag
fails *closed*: `null`, `0`, `""` and the string `"true"` all leave the class
private. A privacy flag that misreads as "public" is the expensive direction to
be wrong in. Remove the key entirely to go back to inheriting.

Two things follow that are easy to get wrong:

- **It is inherited.** A subclass of a private class is private too, whether or not it
  repeats the flag. Both the per-object check and the queryset filter resolve it through
  the class tree, so they cannot disagree about a subclass.
- **It hides the holon, and grants nothing.** Named for what it protects — who
  belongs to the holon — but enforcement covers the record too: the detail page
  and every partial under it return 403, and the name is withheld from search,
  mentions, listings and the CSV/email exports. What it never does is grant
  rights: it is a visibility flag, not a role.

The Outreach network and list classes use it: a network holds the operator's entire
LinkedIn graph, and a list holds who they are approaching.

**Not the same as `internal`.** A holon class can also be marked `"internal": true`, which
keeps its holons out of search, the holon autocompletes, the event-parent list, CSV
matching and the extension's holon picker — for everyone, administrators included. That is
about noise, not privacy: an internal holon's page still opens for anyone allowed to see
it, and `internal` grants and withholds nothing. Tenant boundary holons are internal and
private at once; each flag does its own job. The Django admin is exempt from `internal`,
so an operator can always reach every holon by name there.

### Display flags are not permission flags

Not every config flag grants access. `public-visible` (below) controls only what is
*shown* on the public site and grants no edit rights. Keep the two ideas apart: don't
reach for a capability to make something public. Asking a display flag as if it were a
permission is refused outright, so the two cannot quietly merge again.

| Display flag | What it does |
|---|---|
| **Team candidate** (`team-candidate`) | Lists the step's people under a place's Team on About, as candidates, after the team's own cards. Grants nothing. Set by staff in the Django admin or the open API |

---

## Public visibility (`public-visible`)

**This is not an in-app permission.** It decides what the public site shows and
grants no access to anything inside the app — which is why it lives in its own
document rather than here.

The rule in one sentence: something is on the public site when the relationship
to its parent rests on a step carrying `public-visible`, and its parent is on the
public site too. Something with no parent, such as an organisation, is public
when a public relationship connects it to something public.

⚠️ The setting belongs to the step or journey, not to one holon, so marking a
step of a shared journey publishes **everything** resting on that step.

**See [PUBLICATION.md](PUBLICATION.md)** for the chain, how to publish and
unpublish, how people and organisations are published through what they are
attached to, and what a visitor sees for something unpublished.

---

## What each role can do

The table below summarises who can perform each action. "Global editor" = superuser, staff,
or `trusted_editors`. "Scoped team member" = a person whose membership grants the relevant
capability on the holon **or on any of its ancestors**.

### Holons

One rule covers the work. **Team member** governs a holon's fields and relationships *and*
its memberships — adding someone, moving them, removing them — and lets the holder see the
holon even when its class is private. It passes for global editors and for team members of
the holon **or any of its ancestors**.

**View private** is the read-only counterpart: it lets someone see a private holon without
acting on it.

**Plain organisations are the exception: open means the organisation itself.** A holon of
class exactly *organisation* is open to anyone signed in: creating one, editing its own
details, linking to it, and adding, moving or removing its people on steps that carry no
capability. Its own notes, configuration and invitation pages follow the edit rule with it.
Everything attached to it keeps the team rule: its journeys, a step that carries a
capability, its Telegram chats (connecting, seeing, revoking and moving one), its existing
relationships' notes and step moves (left out of every feed, last note in the conversation
list, History, extension panel, API notes list and Telegram push for anyone else, unless
they are responsible for that link; the conversation list still shows the link's name,
journey and step), its publishing settings and connected publishing accounts, moving it
under another parent, choosing an invitation-page journey whose sign-up step carries a
capability, being responsible for something beneath it, creating inside it and moving the stage of what sits inside it. Every subclass keeps
the team rule, and a
**METIS organisation** — one active in METIS — is also private to its own team.

| Action | Who can do it |
|---|---|
| View a holon's notes / activity | Anyone who can edit that holon. On a plain organisation, another team's relationship notes are left out |
| View a holon's change history | Anyone who can edit that holon |
| Open a holon's **configuration** page (its **Settings** tab) | Anyone who can edit the holon (so anyone signed in, on a plain organisation). Each section inside keeps its own rule: Telegram and change history need edit rights (a plain organisation's Telegram chats are its team's), Journeys needs global edit rights, Import CSV needs the CSV importers group; the section only says where an import starts: the place's Connections, **⋮ More › Import people**, shown to the CSV importers group on any place whose Connections they can open |
| See a holon's **Access** section (who holds which capability) | Anyone who can open that holon's configuration page |
| Edit a holon's fields, logo, and configuration | Anyone who can edit the holon's content |
| Manage a holon's team (add/remove members, edit or move a membership's journey step) | Any **Team member** of the holon or an ancestor. On a plain organisation anyone signed in, except onto or off a step that carries a capability |
| Add a holon relationship | Anyone who can edit the content of the holon it is added from (so anyone signed in, from a plain organisation's page). Where the pair already has a relationship, adding would change it, so the row below applies |
| Edit / delete a holon relationship, move its journey step, read its notes | Any **Team member** of **either endpoint** or an ancestor |
| Create a child holon under a holon (of a class its config allows), or move the stage of one | Global editors, or any **Team member** of the parent or an ancestor. Editing a plain organisation, open to every login, does not let you create inside it or publish what is inside it |
| Create an unrestricted top-level holon | Global editors only. A top-level plain organisation: anyone signed in |
| Create a Coherence event | Global editors, under any holon they can pick. Anyone with **Team member** on a tenant itself (the tenant team's Admin step), inside that tenant only: as a house event directly in the tenant, or under any client or event in it. Nobody else |
| Delete a holon | Superusers and staff only (trusted editors cannot delete) |
| Assign journeys to a holon | Global editors only |

Because scoped rights walk **up** the ancestor chain, a team member of a parent holon can
edit all of its child holons — a Gathering team member can manage its camps' teams and
relationships, and a camp team member can do the same for the camp's experiences.

Managing a relationship from one endpoint never grants edit access to the *other*
endpoint: relating your camp to an organisation doesn't let you edit that organisation.

### People

| Action | Who can do it |
|---|---|
| Add a person to the CRM | Global editors, or anyone with **manage people** on **any** holon |
| Add an existing person to a holon (from the person page, the holon's Team panel, person-create, the extension, Outreach bulk-add, or the API) | Any **Team member** of that holon or an ancestor |
| Edit a person | Global editors; the person themselves; anyone with **manage people** on a holon that person belongs to, or on a holon above it; and, for a person with no login, anyone who can see them |
| View a person's change history | Anyone who can edit that person |
| Delete a person | Superusers and staff only |

Adding a person asks only that you run *something* — a camp lead enrolling a
participant, a conversation host adding a guest. It used to ask for standing on
a **domain**-type holon, which refused camp leads: a camp is a different class,
and the check was an exact class match. Handing that person a **login** is a
separate, narrower question — see below.

### Journeys and users

| Action | Who can do it |
|---|---|
| Manage journeys (journey editor, Journeys settings, creating and duplicating a journey in the shared catalog) | Global editors only |
| Edit a journey and its steps | Global editors, or any **Team member** of the **single holon that carries it** — provided no class offers it |
| Create a person's **login**, or email them a set-password link | Global editors, or anyone with **manage logins** on a holon that person belongs to, or on a holon above it — except when the person is themselves a global editor |
| Run CSV imports | Superusers and members of `csv_importers` |

**A journey belongs to one holon, or to nobody.** A scoped editor may rewrite a journey
only when exactly one holon carries it and no class offers it to others — that journey is
that holon's own working sequence. The moment a second holon runs it, or a class offers it
to every holon of that class, it is shared: shared journeys belong to global editors,
because a step renamed in one place would change what everyone else is looking at.

A brand-new journey has no holon at all, which is why *creating* one — and *duplicating*
one into the shared catalog — stays with global editors. A Coherence event team duplicates
through their own route instead, which attaches the copy to their event.

**Manage logins, in plain terms.** Ticking **Manage logins** on a journey step lets
everyone sitting at that step create a login for, and email a set-password link to, anyone
who belongs to their holon — and to every holon underneath it. A gathering-level grant covers
its camps; a camp-level grant covers only that camp, never the gathering above it.

**Nobody sees a password.** **Create login** asks only for an email address. The person
is emailed a link to choose their own password; it works once, for 3 days, and after that
they can use *Forgot password?* on the sign-in page. Signing in before using it, with a
sign-in link from the sign-in page, also ends it; they can then use *Forgot password?* to
choose a password. The link is also shown once, with a
**Copy** button, for sending it another way. **Email a set-password link** sends a fresh
one (an invite if they have never signed in); their current password keeps working until
they use it. To lock someone out, make their login inactive in the admin.

**A new login gets the apps of whoever creates it.** Every app the person pressing
**Create login** can open is granted to the new login, kept as an ordinary grant that
outlives the creator's own role. Nothing else of the creator's is copied: no staff status,
no editor group. So someone with **Manage logins** at a camp hands out their own apps with
every login they create.

**It needs a way onto the person's Settings tab.** The Create login and Email a
set-password link controls live on a person's **Settings** tab, and that tab opens for whoever may edit
that person. For someone who already has a login, that is **Manage people**; someone with
no login yet can be edited by anyone who can see them (for example **Team member** or
**View private** on their holon or above). Creating their login closes their Settings tab
to holders without **Manage people**, so they can no longer reach its Email a
set-password link control. Tick **Manage people** on the same step to reach people with and without a login.

It never applies to a full administrator. If the person whose login you are trying to
manage is a superuser, staff, or a trusted editor, you are told *"Only a full administrator
can manage the login of another administrator"*, however much standing you have. That is
deliberate: without it, a camp-level right could be turned into administrator access by
taking over an administrator's login and signing in as them.

It also never applies to someone in no holon at all — there is no holon for the grant to
reach, so only a global editor can give that person a login.

**Nobody holds it until it is ticked.** No step carries **Manage logins** out of the box.
Until an administrator ticks it on a step, creating logins and emailing links stays exactly
where it was: global editors only.

**Signing in as someone.** Staff may sign in as anyone who is not themselves staff. Someone
with **Manage logins** may sign in as one of their own people — a person whose every holon
is one they manage logins for, and who holds no permission, app or group they do not — from the
**Sign in as** button in that person's login section. It is for helping someone, or seeing
what they see. A note on the person's record says who signed in as them and when the
session ended (Release or Log out); nothing is emailed and there is no time limit. While
signed in as someone, nobody — staff included — can change that login's email or password
(in the CRM, the profile or the admin), create logins or email set-password links, link a Telegram chat, or sign
in as a third person: those are refused with *"Not while signed in as someone else."* Press
**Release** on the bar at the top to be yourself again.

### Coherence

| Action | Who can do it |
|---|---|
| Access Coherence (conversations, transcripts, journeys) | Members of `coherence_users` only |

Coherence access is a deliberate opt-in: it does **not** follow from being a superuser,
`is_staff` or `trusted_editors`. The Coherence navigation item and all Coherence-related sections
(Home's Conversations tab and the webhooks on Home › Settings, person detail, holon detail,
note links) appear only for users with Coherence
access.

Coherence access is a **door, not a permission**. Being in `coherence_users` lets you
reach the Coherence screens; what you may change once you are there is the same question
as everywhere else — can you edit the event holon the conversation belongs to. Group
membership on its own grants no editing.

---

## What different users see

**Global editors** land on the Activity / dashboard page and see the operational
navigation (Activity, Calendar, Kanban), the Journeys settings card, the Chrome extension
download card, and the option to clear focus (view "All").

**Scoped users** (team members without global edit access) are taken to the detail page of
the first holon they are a **Team member** of. Their focus is scoped to their team holons
and those holons' ancestors. If they hold it nowhere, they remain on the landing page.
