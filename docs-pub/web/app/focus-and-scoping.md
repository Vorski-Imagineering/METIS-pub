# Focus: The Holon Scoping Model

**Focus** is the single most load-bearing idea in METIS. It scopes nearly every list, shapes
almost every URL, and gates what you can create. Understanding it makes the rest of the app
make sense. This page is referenced by every other guide, so it's explained here once, in
full.

New to the shell? Read [Getting Started](getting-started.md) first for the strip, the
band and their tabs.

---

## What a Focus holon is

Your **Focus** is the holon (an organisation, camp, event, …) you're currently scoped to —
your "I'm working within this" setting, which the screen calls your **place**. Besides a
holon, there are two places that are not a holon:

- **Home** — your own pages: Today, Actions, Outreach, About, Conversations and Settings.
- **All** — everything you have access to, across all holons.

Both mean "no Focus". Which of the two you see depends on the page: your own pages show
Home, every other page with no Focus shows All.

The place switcher sits at the left of the dark strip at the top of every page. It names
your place, with its picture (a **house** for Home, a **globe** for All). Under the strip,
the band's header shows what the page is about, its picture, name and kind, with the tabs
under it.

## How to switch Focus

Open the place switcher. Under its **Focus on…** box it lists **Here** first when a holon
is on screen, then **Home** (your own place), then **your places** (the holons you're a
member of), and **All** (the globe) last. Type in the box to narrow the list; from two
letters it also finds places beyond your own. Pick a holon to focus on it. Pick **All** to
clear Focus and open All's first tab. Pick **Home** to clear Focus and open Home › Today.

From inside a place you can also go one level down. Open a holon that sits in the place
(a quest, a camp) on its full page: the switcher then reads "<place> › <holon>", and
**Here** lists that holon. Choose it under **Here** to make it your Focus; you land on its
Overview.

## Where you start

Signing in opens **Home › Today** (`/me/`), whatever place you were in last. If you
opened a page while signed out, signing in takes you back to that page instead. To go
back to a place, open the switcher: your places are listed **Active** before **Past**,
the ones you opened most recently first, then the ones you are on the team of.

Following someone's link to a place's page shows you that page in that place: the address
always says whose page it is (see below).

## What changes when you switch

Switching Focus re-scopes the app to that holon, and the band's tabs follow it:

- **Overview** is what is going on in the holon: its to-do list and its feed. **About** is
  the holon's own page.
- **Outreach** and **Calendar** show that holon's items.
- **Connections** lists the people and organisations under that Focus — and the tab only
  appears when the Focus actually has people. A Focus with no people but other holons
  under it or linked to it shows an **Organisations** tab instead.
- **App sections** (Camps, Gatherings, Quests, Conversations, …) list records under that
  Focus, and each tab only shows when the Focus has those records.
- **History** and **Settings** come last, for the people who may open them.

In **All** you see everything you have access to, unscoped, with the same section tabs but
no Overview or About. **Home** has its own tabs: Today, Actions (if you use Audax's My
actions), Outreach (for people with broad edit rights), About (when your account has a
person), Conversations (if you use Coherence) and Settings. Home's Outreach lists the
people and organisations you are responsible for, from every place.

## Why the Focus lives in the URL

Every page address says **whose page it is, then the tab**:

| Address | Whose page |
|---|---|
| `/me/`, `/me/actions/`, `/me/outreach/`, `/me/profile/`, `/me/my-conversations/` | Home: your own |
| `/all/connections/`, `/all/outreach/`, … | All: no place, everything you may see |
| `/<place>/`, `/<place>/about/`, `/<place>/connections/`, `/<place>/calendar/`, … | A place, by its readable name (its slug) |
| `/<place>/<holon>/`, `/<place>/<holon>/about/` | A holon opened inside a place (a quest in its organisation). A Local Gathering's Overview opens as its own place, `/<gathering>/` |
| `/person/<number>/`, `/<place>/person/<number>/` | A person, on their own or opened inside a place |
| `/settings/` | Your own settings: your account |
| `/all/settings/`, `/all/settings/<page>/` | The system's settings (journeys, classes, apps, agents, …) |

This is deliberate and has real benefits:

- **Bookmarking** a page reopens it with the same place. The one exception is a Local
  Gathering's Overview opened inside another place: it opens as its own place,
  `/<gathering>/`.
- **Sharing a link** with a teammate opens the identical view for them (subject to
  their access), with the same exception for a Local Gathering's Overview.
- **Reloading** keeps the place, even if you chose another place in a different tab.

Changing Focus in the switcher opens the new place's own address. Addresses used before
this layout (such as `/core/people/` or `/welcome/`) no longer open anything: update any
bookmarks you kept.

## Creating things while focused

Focus also determines **where new things are created**. When you create a record that lives
under a holon (a camp, a quest, a mission, …) while focused, it's parented to your current
Focus automatically. If a create flow needs a parent and you have **no Focus set**, either
set a Focus first or expect the flow to ask you to — creating a child holon with nothing to
attach it to doesn't make sense.

## Focus vs. permissions

These are two different things and both matter:

- **Focus** controls *scope* — which records you're currently looking at.
- **Permissions** control *visibility and rights* — which apps and tabs you can reach at
  all, and what you can do with them.

A tab can be missing because you lack access to that app (permissions) **or** because
your current Focus has none of those records (scope). See
[Access and permissions](../../core/access-and-permissions.md) to tell the two apart.

## Common gotchas

- **"Why don't I see this record?"** — usually the wrong Focus is selected. Check the place
  switcher at the top left; switch to the right holon or to **All**.
- **"Why can't I create this?"** — often no Focus is set when the flow needs a parent holon.
  Set a Focus and try again.
- **A different scope after signing in** — signing in opens **Home**, whatever place you
  were in before you signed out (unless you opened a page while signed out: then you go
  back to that page). Open the place switcher to go back to a place.
