# Places and addresses

**Your place** is the single most load-bearing idea in METIS. It scopes nearly every list,
shapes almost every URL, and gates what you can create. Understanding it makes the rest of
the app make sense. This page is referenced by every other guide, so it's explained here
once, in full.

New to the shell? Read [Getting Started](getting-started.md) first for the strip, the
band and their tabs.

---

## What a place is

Your **place** is the holon (an organisation, camp, event, …) the page you are on belongs
to: your "I'm working within this". Some guides still call it your **Focus**. Besides a
holon, there are two places that are not a holon:

- **Home** — your own pages: Today, Places, Actions, Outreach, About, Conversations and
  Settings.
- **All** — everything you have access to, across all holons.

Both mean "no holon". Which of the two you see depends on the page: your own pages show
Home, every other page with no holon shows All.

The page's address says which place it is in (see below), and the band under the dark
bar names it: its header shows the place's picture, name and kind (a **house** for Home,
a **globe** for All), with the tabs under it. The dark bar itself names no place.

## How to go to another place

- **Your places** are Home's **Places** tab (`/me/places/`): the holons you are on a team
  of or a member of, **Active** first, then **Past** (greyed). The ones you opened most
  recently come first, then the ones you are on the team of. Type in **Search places** to
  narrow the list; click a place to open its Overview. Each place is a card: its picture,
  name, kind and a few lines about it.
- **Any place you may see**: type its name in the search box in the dark bar at
  the top left.
- **All**: the globe in the dark bar opens All's first tab.
- **Home**: your picture at the right of the dark bar opens Home › Today.

From inside a place you can also go one level down. Open a holon that sits in the place
(a quest, a camp) on its full page: its header names the place above it, and the band
holds the holon's own tabs.

## Where you start

Signing in opens **Home › Today** (`/me/`), whatever place you were in last. If you
opened a page while signed out, signing in takes you back to that page instead. To go
back to a place, open Home's **Places** tab.

Following someone's link to a place's page shows you that page in that place: the address
always says whose page it is (see below).

## What changes in another place

Opening another place re-scopes the app to that holon, and the band's tabs follow it:

- **Overview** is what is going on in the holon: its to-do list and its feed. **About** is
  the holon's own page.
- **Outreach** and **Calendar** show that holon's items.
- **Connections** lists the people and organisations under that place — and the tab only
  appears when the place actually has people. A place with no people but other holons
  under it or linked to it shows an **Organisations** tab instead.
- **App sections** (Camps, Gatherings, Quests, Conversations, …) list records under that
  place, and each tab only shows when the place has those records.
- **History** and **Settings** come last, for the people who may open them.

In **All** you see everything you have access to, unscoped, with the same section tabs but
no Overview or About. **Home** has its own tabs: Today, Places, Actions (if you use Audax's
My actions), Outreach (for people with broad edit rights), About (when your account has a
person), Conversations (if you use Coherence) and Settings. Home's Outreach lists the
people and organisations you are responsible for, from every place.

## Why the place lives in the URL

Every page address says **whose page it is, then the tab**:

| Address | Whose page |
|---|---|
| `/me/`, `/me/places/`, `/me/actions/`, `/me/outreach/`, `/me/profile/`, `/me/my-conversations/` | Home: your own |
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
- **Reloading** keeps the place, even if you opened another place in a different tab.
  Nothing is remembered behind the scenes: the address alone decides.

Going to another place opens that place's own address. Addresses used before this layout
(such as `/core/people/` or `/welcome/`) no longer open anything: update any bookmarks
you kept.

## Creating things in a place

Your place also determines **where new things are created**. When you create a record that
lives under a holon (a camp, a quest, a mission, …) from a place's page, it's parented to
that place automatically. If a create flow needs a parent and the page you started from is
in **no place** (Home or All), the form says so: open the place first and create it from
there — creating a child holon with nothing to attach it to doesn't make sense.

## Place vs. permissions

These are two different things and both matter:

- **Your place** controls *scope* — which records you're currently looking at.
- **Permissions** control *visibility and rights* — which apps and tabs you can reach at
  all, and what you can do with them.

A tab can be missing because you lack access to that app (permissions) **or** because
your current place has none of those records (scope). See
[Access and permissions](../../core/access-and-permissions.md) to tell the two apart.

## Common gotchas

- **"Why don't I see this record?"** — usually you are in the wrong place. Check the
  band's header under the dark bar; open the right holon from Home's **Places**, or
  click the globe for **All**.
- **"Why can't I create this?"** — often the page is in no place when the flow needs a
  parent holon. Open the place and try again from there.
- **A different scope after signing in** — signing in opens **Home**, whatever place you
  were in before you signed out (unless you opened a page while signed out: then you go
  back to that page). Open Home's **Places** tab to go back to a place.
