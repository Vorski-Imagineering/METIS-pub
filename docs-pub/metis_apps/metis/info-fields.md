# Additional Fields (Info Field Configuration)

Info fields — shown in the UI as a holon's **Additional fields** — let you define
structured, custom data for a holon class: things like format, capacity, theme, links to
videos, photo slideshows, or any other detail you want to collect and display. They work
for **any holon class** — organisations, camps, events, and so on — not just camps.

This is one piece of a holon class's configuration. For the bigger picture of holons and
their classes, see [Holons and classes](holons-and-classes.md).

Two parts, set in two places:

- The **schema** (which fields exist, their types, whether they show publicly) is defined
  once on the holon **class** — see [Holons and classes](holons-and-classes.md) for
  how class configuration and inheritance work.
- The **values** are filled in per holon, on that holon's page in the CRM.

The schema is configured in Django admin. Staff may also add a field through the open API
(`POST /api/v1/classes/{object_kind}/{slug}/info-fields`), which only adds: changing or
removing a field stays in admin. Because the schema lives on the *class*, it applies
to every holon of that class. Where different contexts need different fields (for example,
each event's camps needing their own fields), that's done by giving each context its own
subclass with its own schema — you don't edit fields on individual holons.

---

## How it works

- **The schema lives on the holon class.** You define which fields exist, their types, and
  whether they appear publicly, in the class's `info_field_groups` configuration. Like all
  class configuration, it's resolved up the class's ancestor chain, so a subclass inherits
  its parent's fields unless it defines its own.
- **Values live on each holon.** Each holon fills in its own values for those fields.
- **The public view page** shows only fields that are public on that holon and have a
  non-empty value. A field is public when its type says so (`public_visible: true`),
  unless the holon has its own choice for it (see [Public display](#public-display)).
- **The CRM holon page** shows each group as one block, with the group's title and help
  text at the top, and all of its fields inside, open for anyone who may edit the
  holon. The group saves as one whenever a field in it is changed or left, and
  **Saved** shows beside the group's title.
- **Public or private is marked once, on the group**, not on each field: `public`,
  `private`, or `mixed` when the fields in a group disagree, counting the holon's own
  choices. To see which field is which, open the holon's Configuration page and look at
  **Fields on the public page**.
- **Photos** in a slideshow field save the moment you add or remove one.

---

## Step 1 — Define fields on the holon class

The field schema is part of the class's configuration, which is changed through the team's
reviewed process (see [Holons and classes → Viewing and changing a class's
configuration](holons-and-classes.md#viewing-and-changing-a-classs-configuration)). The
schema is an `info_field_groups` list of ordered groups, each with a title and a list of
fields:

```json
{
  "info_field_groups": [
    {
      "title": "Basics",
      "help_text": "Public-facing details shown when visible and filled.",
      "fields": [
        {
          "key": "format",
          "label": "Format",
          "type": "select",
          "options": ["Workshop", "Talk", "Unconference", "Social"],
          "public_visible": true,
          "help_text": "What format will this take?"
        },
        {
          "key": "capacity",
          "label": "Capacity",
          "type": "text-line",
          "public_visible": true,
          "help_text": "Approximate number of participants."
        }
      ]
    }
  ]
}
```

Fields are displayed in group order, then field order. Field keys must be unique across
all groups for a given class.

---

## Field definition reference

| Property | Required | Description |
|---|---|---|
| `key` | yes | Unique identifier for this field within the class. Use lowercase with underscores (e.g. `session_format`). Changing the key after holons have saved values will orphan those values. |
| `label` | yes | Human-readable label shown in the CRM and on the public page. |
| `type` | yes | One of `text-line`, `text-area`, `select`, `video`, `slideshow`, `button`, `link`, `date`, `time`, `duration`, `checkbox`, `playlist`, `timezone`, or `place`. |
| `options` | only for `select` | Ordered list of choices. Each is either a plain string, or an object `{"value": ..., "label": ..., "icon": ...}` — see the `select` notes below. |
| `button_text` | only for `button` | Label displayed on the button. Defaults to `label` if omitted. |
| `public_visible` | yes | `true` to show this field on the public page; `false` to keep it CRM-only. |
| `help_text` | no | Guidance shown above the field in the CRM edit form. Not shown publicly. |
| `help_link` | no | URL to detailed help documentation. When present, a Help button is shown alongside the help text in the CRM edit form. Not shown publicly. |

### Field types

| Type | Renders as | Stored value |
|---|---|---|
| `text-line` | Single-line text input | String |
| `text-area` | Multi-line text input | String |
| `select` | Multi-select dropdown with chips, fixed option list | List of strings |
| `video` | YouTube URL input → embedded iframe (16:9) on display | Normalized `https://www.youtube-nocookie.com/embed/<id>` URL string |
| `slideshow` | Per-photo upload UI with remove buttons → fade-transition Splide carousel on display | List of media URL strings |
| `button` | URL input in the CRM → labelled link button on display | URL string |
| `link` | URL input in the CRM → the address as a plain link on display | URL string starting `http://` or `https://` |
| `date` | Date picker in the CRM → displayed as "23 Oct 2026" | ISO `YYYY-MM-DD` string |
| `playlist` | YouTube playlist link plus a Landscape / Portrait choice in the CRM → YouTube's playlist player on display | `{"list": "<playlist id>", "orientation": "landscape"}` |
| `time` | Time picker in the CRM → shown as typed, e.g. "09:30" | 24-hour `HH:MM` string |
| `timezone` | Ordinary text box in the CRM → shown as typed | An IANA timezone name, e.g. `America/Merida` |
| `duration` | Number box (minutes) in the CRM → shown in words, e.g. "1 hour 30 min" | Whole number of minutes |
| `checkbox` | A tick box in the CRM → shown as "Yes" or "No" | `true` or `false` |
| `place` | A dropdown of the gathering's places in the CRM → the place's name on display | The place's id (not its name) |

Leaving `type` out, or setting it to `""`, means `text-line`. Any other value is
refused when the class is saved: a type the app does not know has nothing to
display or edit it.

#### `select` notes

Options come in two interchangeable shapes:

- **Plain string** — `"Workshop"` acts as both the stored value and the display label.
- **Object** — `{"value": "mind", "label": "Mind", "icon": "brain"}` separates the stable
  stored value from the display label, and may add an optional icon shown next to the
  label on chips, cards, and detail pages.

Rules:

- `value` and `label` are required on object options; the stored value is always the
  `value` string, so labels can be reworded later without touching saved data.
- `icon` is optional and must be a key from the shared icon set; an unknown key falls back
  to showing the label alone. Icons accompany the label — they never replace it.
- The two shapes can be mixed in one `options` list, and existing string-option fields
  keep working unchanged.
- Saved values are validated against the configured options: a value not in the list is
  not stored.

#### `video` notes

- Accepts any common YouTube URL form: `youtube.com/watch?v=…`, `youtu.be/…`, `youtube.com/shorts/…`, `youtube.com/embed/…`. Any other URL is refused with a message — in the CRM it appears beside the field, your typed text stays in the box, and the video already stored is kept. Clearing the field removes the video.
- The embed is rendered in a responsive 16:9 wrapper on both the CRM and public pages.

#### `button` notes

- The `button_text` is set once on the class's schema and shared by all holons of that class. Each holon provides its own URL as the field value.
- If the URL value is empty, the button is not shown on either the CRM display or the public page.
- If `button_text` is omitted from the schema, the field's `label` is used as the button text.

#### `link` notes

- A web address that must start `http://` or `https://`, e.g. `https://example.org/after`. It is checked when you save: a bare address such as `example.org`, a `mailto:` address or a `javascript:` link is refused with a message, and nothing is saved.
- A blank value can be saved; it clears the link.
- Unlike `button`, a `link` has no button text: the address itself is shown as the link.

#### `time` notes

- A time of day in 24-hour form, `HH:MM` — `09:30`, `21:05`. It is checked when you save: `9:30`, `24:00` or `09:30:00` is refused with a message, and nothing is saved.
- A blank value can be saved. An experience's **Starts** field is this type: it orders the experiences within a day on the public programme (see [Experiences](../gathering/experiences.md)).

#### `duration` notes

- A length in whole minutes — `45`, `90`, `1440`. At least 1, with no upper limit. It is checked when you save: `0`, `-5`, `1.5` or `abc` is refused with a message, and nothing is saved.
- A blank value can be saved. An experience's **Length** field is this type: with its **Starts**, it gives the end of the session (see [Experiences](../gathering/experiences.md)).

#### `checkbox` notes

- A yes/no marker: an action's "commitment", a quest's "focus this week". A ticked box shows "Yes"; an unticked one shows "No", the same as one never ticked, and counts as answered in a chapter.
- Through the API, send `true` or `false`. The words `"true"`, `"false"`, `"yes"`, `"no"`, `"on"`, `"off"`, `"1"` and `"0"` are read the same way; anything else is refused.
- The action and quest lists on the API can be filtered on it: `GET /api/v1/actions?info_field=commitment:true` (see the live schema at `/api/v1/docs`). `commitment:false` also finds a box never saved.

#### `timezone` notes

- Type the timezone's IANA name in the form Area/City — `America/Merida`, `Europe/Lisbon`, `Asia/Karachi`. It is checked when you save: a typo such as `America/Merdia`, a bare `UTC`, or an old alias such as `Mexico/BajaSur` is refused with a message, and nothing is saved.
- A blank value can be saved. For a local gathering that is caught before the next deploy (see below), because the site judges the gathering's dates in its timezone.

#### `place` notes

- One of the places of the gathering the holon belongs to, or none. Organisers keep the list in the gathering's **Places** section (see [Camps and gatherings](../gathering/camps-and-gatherings.md)).
- The dropdown offers only those places, and they are the only values a save accepts — in the CRM, on the create form and through the API. Anything else, a typed name included, is refused with "is not one of the offered options", and nothing is saved.
- The place's id is stored, never its name, so renaming a place shows the new name everywhere at once.
- An id the gathering no longer has (the holon moved to another gathering) shows as no place. Its dropdown says "Unknown place" and keeps the id until someone picks another.
- An experience's **Where** field is this type (see [Experiences](../gathering/experiences.md)).

#### `playlist` notes

- Paste any YouTube link that contains `list=` — the playlist page, or a video opened from inside the playlist. The playlist is stored, never the single video. A link with no `list=` is refused with a message.
- Choose **Portrait** when the playlist is mostly Shorts: YouTube plays those in a vertical player, which a wide box would show between black bars. Landscape is the default.
- The player shows the first video's thumbnail straight away; the videos play from `youtube-nocookie.com`.
- Clearing the link removes the playlist. Through the API, send either a playlist link or `{"list": "<playlist id or link>", "orientation": "portrait"}`; reading returns the object.

#### `slideshow` notes

- Photos are uploaded one at a time via the CRM edit UI. Each upload immediately posts and re-renders the photo grid; there is no separate save step for slideshow fields.
- Accepted formats: JPEG, PNG, GIF, WebP. Maximum 5 MB per photo.
- On display (CRM and public), the photos render as a Splide carousel: fade transition, autoplay every 4 s, photos shown with `object-fit: contain` so they are fully visible. On the public page the navigation arrows and pagination dots are hidden.

---

## Step 2 — Fill in values per holon

Open a holon in the CRM. The **Additional fields** section shows all configured fields.

Each field renders as the appropriate input type, already open, and the group saves as
you change it. Values are stored on the holon under `infos["info_fields"]`, for example:

```json
{
  "info_fields": {
    "format": ["Workshop"],
    "capacity": "40",
    "internal_notes": "Needs AV support",
    "intro_video": "https://www.youtube-nocookie.com/embed/dQw4w9WgXcQ",
    "photos": [
      "/media/pages/media/my-holon/photos/abc123.jpg"
    ]
  }
}
```

Value shapes by field type:

- `text-line`, `text-area` — string
- `select` — list of strings (multi-select)
- `video` — string (normalized embed URL, or empty string once cleared)
- `slideshow` — list of strings (media URLs)
- `date` — an ISO `YYYY-MM-DD` string; it is displayed as "23 Oct 2026", and the
  public API returns the ISO form so a client can format it however it likes
- `button` — string (URL; leave empty to hide the button)
- `link` — string (an `http://` or `https://` URL, or empty)
- `time` — a 24-hour `HH:MM` string
- `duration` — a number of minutes (an integer, not a string)
- `checkbox` — `true` or `false`
- `place` — a string: the id of one of the gathering's places, or empty
- `playlist` — object `{"list": "<playlist id>", "orientation": "landscape" | "portrait"}`, or `{}` when empty

---

## Gatherings come with seven of these

A **gathering** (`local_gathering`) already carries a *Gathering details* group,
so you do not have to define it: **Start date**, **End date**, **Place**,
**Tagline**, **Tickets** (a button), **Photos** (a slideshow) and **Videos** (a
playlist). All seven are public, so filling them in puts them straight on the gathering's page and in its
public API. Camps and Coherence conversations do not get them.


They also carry **Timezone**, which is not public. The site judges a gathering's
dates — "happening now", "in 3 days" — in that timezone, so a gathering is not
shown as live the evening before it starts. It is required when a gathering is
created, and a gathering without a valid one stops the next deploy until it is
set.

## Chapters — how much is filled in

A group with `"progress": true` is a **chapter**:

```json
{"title": "Why", "help_text": "…", "progress": true, "fields": [ … ]}
```

A chapter counts how many of its fields hold a value: "1 of 4". It is **done** when
every field in it is filled. Empty means the same as on the page: an empty text, a
selection with nothing chosen, a slideshow with no photos, or a place the gathering no
longer has. Nothing is stored — the count is made each time it is shown, from the values
the holon already has. A group without `progress` is an ordinary section and does not
count; a group marked `progress` with no fields is not a chapter.

Where it shows:

- **The holon's page**, in its **Chapters** section (the `metis.info_progress`
  section): one box per chapter with its count, each a link to that chapter's section
  below. With exactly six chapters a hexagon is drawn too, one side per chapter, solid
  when the chapter is done. Saving a group updates the counts without a reload.
- **The welcome page** of the Gathering site: **Your camp** shows each holon you are on
  the team of that has chapters, with a button to the next chapter to fill in; below it,
  the other holons beside yours, with their counts only — never what they wrote.
- **The API**: [`GET /api/v1/holons/{holon_id}/info-progress`](../../api/v1-PLAYBOOK.md).

Every **camp** has six chapters from the camp canvas — Why, Who, Why join, Experience,
Programme, and Reach and run — 17 fields, none of them public. Camp types that define
their own fields (México and 2026 camps) keep theirs, and the 2022 and 2024 Portugal
camps have none.

---

## Public display

On the holon's public view page — gathering, camp, experience and organisation
pages all render info fields — fields are shown when both conditions are met:

1. The field is public on this holon: the holon's own choice for it, or, when it has
   none, `public_visible` on the field definition.
2. The holon has a non-empty value for that field.

### Each holon's own choice

The type's `public_visible` is one answer for every holon of the type. Each holon can
differ, field by field: on the holon's **Configuration** page, the **Where this appears**
section lists **Fields on the public page**, one switch per field. Anyone who can edit
the holon can switch a field on or off; it saves at once. Only people who can edit the
holon see the switches. The list appears only for a holon whose type can be on the
public site.

- **A field nobody has switched follows its type**, and its row reads "as the type".
- **A switched field** reads "this camp only" (or the holon's own type), and shows or
  hides the field on that holon's public page alone; other holons of the type are
  unchanged.
- **As the type** drops the holon's own choice, and so does switching the field back to
  what its type says. Only differences from the type are kept, so a later change to the
  type still reaches every holon that never chose otherwise.
- A holon's editors can put on its public page a field the type keeps hidden. Nothing
  stops a field meant to stay internal from being shown this way, so check before you
  switch one on.

The same choices can be read and written through the open API: `public_fields` on
`POST /api/v1/holons/{holon_id}/update`, and in the holon's response.

---

## Site-wide person fields

People can have info fields too. They are **site-wide**: declared once, on the person
class, and shown on every person's page. Use them for something you want to know about
everybody, such as a T-shirt size or dietary needs. A field that depends on someone's
role (camp leader, volunteer) does not belong here: it belongs on the membership that
gives them the role.

- **Declared on the person class.** In Django admin, open the class of kind **Person**
  (there is one, `person`) and add `info_field_groups` to its **Config**, written exactly
  as for a holon class. A group's heading is its `title`, or its `label`:

  ```json
  {"info_field_groups": [{"label": "About you", "fields": [
    {"key": "tshirt_size", "label": "T-shirt size", "type": "choice", "options": ["S", "M", "L", "XL"]},
    {"key": "dietary_needs", "label": "Dietary needs", "type": "text-line", "public_visible": true}
  ]}]}
  ```

- **Shown on every person page**, in their own section under the person's profile, one
  block per group. Someone who can edit the person sees the fields open, and each group
  saves as you change it: there is no Save button. Everyone else sees the values.
- **`public_visible`** shows a field with a value on the person's public page and their
  share link. Other fields never appear there. There is no per-person choice.
- **Built-in keys are refused.** A person already holds a few values that pre-date these
  fields: `locations`, `locations_backfilled`, `linkedin`, `interest` and `participation`.
  A person field may not use one of those keys; the admin refuses the save, naming the
  key. The Interests and Locations on the person page keep their own editors.
- **Types.** Any type that is set by value and does not take its choices from a parent
  record: `text-line`, `text-area`, `choice`, `select`, `date`, `time`, `duration`,
  `checkbox`, `timezone`, `link`, `video`, `button`, `playlist` and `question-list`. A `slideshow`
  (its photos are files of a holon) and a `place` (its choices are a gathering's places)
  are refused.
- **The open API** reads and writes them as `info_fields` on the person routes (see the
  [API playbook](../../api/v1-PLAYBOOK.md#site-wide-person-fields)).

---

## Gotchas

**Renaming a key breaks existing values.** If you change a field's `key` on the class
after holons have already saved data, the old values remain in storage but are no longer
linked to the field — they become invisible. Treat keys as permanent once holons have
data.

**Removing a field from the schema hides its values** from the CRM form and public page,
but the data stays in the holon's `infos` JSON. It is not deleted.

**Select values are stored as plain strings inside a list.** If you change or remove an
option from a `select` field's `options` list, holons that previously saved that option
will still display the raw string (it just won't match any current option in the
dropdown).

**Slideshow photos are not garbage-collected when removed from the field.** Clicking the
remove button unlinks a photo from the holon's value list, but the underlying file
remains in storage. Hard-deletes of orphaned media must be done out of band.
