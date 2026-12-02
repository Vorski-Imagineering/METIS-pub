# METIS App: Invite — Signup

This page covers setting up and running a holon's sign-up pages: the public pages where
people join a holon on a journey.

## Setting up a gathering's invitation page

People who may manage a gathering's invitation (they have access to Invitations and may edit
the gathering) find its sign-up pages on the holon's **Settings** page, with **Create
invitation page** when the gathering has none yet. All › Invitations lists every page. Clicking
a page's name opens its settings in the side panel. While its public invite page is not
configured, they also see **Set up this invitation**; visitors see only the "not configured
yet" notice.

When you create or edit an invitation page, the "Journey new sign-ups start on" list shows only the
journeys the page's holon offers, the same list as when adding a person to that holon.

## Creating a sign-up page

**Create invitation page** opens a form (in the side panel when you start it from a holon's
page). It opens with a note saying who people join: everyone who fills in the page joins that
holon, on the journey you choose.

- **Name in the link**: leave it empty for the holon's main page. The address the page will
  have shows under the field as you type, and it can't be changed later.
- **Journey new sign-ups start on**: required. Only the journeys the holon offers are listed,
  and the chosen journey's description shows under the list. If you may create journeys, a
  **Create a journey** link opens the new-journey page in a new tab; a new journey shows in the
  list only once it is also added to the holon.
- **Visual template**: how the page looks. It is shown when more than one template fits.

## What happens when someone signs up

- They are added as a **new person**. They are never matched to someone already in METIS, even
  with the same email, so someone who signs up twice appears twice.
- They join the page's holon on the page's journey, at its "signed up" step (its first step
  when it has none).
- Answers to the form's own questions are kept on that membership.
- Their timeline gets a sign-up note with the page's address and every answer, and a
  "Membership created: <name> → <holon> (<journey>)" note.
- If the page collects organisation details (in the page's settings), the organisation is added
  and linked to the holon on the journey set there.
- They then see the page's thank-you page.

A page whose journey is deleted or has no steps takes no sign-ups and tells visitors it is not
set up yet.

## Joining the parent too

A sign-up page can also make people members of the place's parent, in the same step. An
experience's page can, for example, sign people up to the experience and to the organisation
that runs it, each on its own journey.

- In the page's settings, **Also join <parent> on** lists the parent's journeys, with
  "— no —" first. It is off by default, so existing pages are unchanged.
- Each sign-up then makes the person a member of the place and of its parent, in one step. The
  parent membership is plain: its journey and that journey's first step. Custom answers stay on
  the place's membership only. The person's timeline names the place they came through.
- The parent's own people list holds everyone who joined through any of its places, and its
  Memberships column names the place. The place's own list is that place's guests.
- Only someone who may add people to the parent can set or change it. Anyone who may edit the
  page can turn it off. Someone else sees the choice as text and, if they try to change it, a
  message saying nothing was changed.
- If the parent's journey is deleted, has no first step, or the place has lost its parent, the
  page takes no sign-ups until it is fixed. The page's settings show a warning naming it.

Experiences list their pages and journeys in their Settings.

## More than one sign-up page

A holon can have several sign-up pages — say one for participants and one for
collaborators, each putting people on a different journey.

- The first page is the holon's **main page**, at `/invite/<holon>/`. Leave
  **Name in the link** empty to create it.
- Every further page needs a name, which becomes its own address: a page named
  `collaborators` is at `/invite/<holon>/collaborators/`, with its own thank-you
  page at `/invite/<holon>/collaborators/success/`.
- Names use lowercase letters, numbers, hyphens and underscores. `success` and
  `cms` can't be used, because those addresses are already taken.
- A name **can't be changed later**, so links you have shared keep working.

On the holon's **Settings** page, each page has its own **Edit**, **Edit Goodbye
Page** and **View/Sharing Link** buttons, and **Add another sign-up page** creates
the next one. Each page has its own journey, form fields, look and text.

## Adding your own CSS

In a page's settings, under **How the page looks**, there is a **Custom CSS** box. What you
type there is saved when you click outside the box and is live at once for every visitor of
that page, its thank-you page included. Your rules win over the visual template, so you do
not need `!important` (and it is refused).

The box refuses these, and says so:

- the `<` character, which could end the stylesheet and put other markup on the page, and the
  backslash `\`, which could spell a refused word in code;
- `@import`, `url()`, `image-set()` and anything else that loads a picture, font or file from
  anywhere, because CSS that loads from elsewhere can pass what a visitor types to someone
  else;
- a `{` or `}` without its partner, or an unclosed comment or quote, which would let your rules
  reach past your own block;
- `!important`, which could uncover the hidden field that keeps robot sign-ups out;
- more than 20,000 characters.

To remove your CSS, empty the box.

## Changing the form's questions

The questions a sign-up page asks are changed in the screen; there is no API for it (see
[Done in the screen, not the API](../../api/v1-PLAYBOOK.md#done-in-the-screen-not-the-api)).

1. Open the page's settings in the side panel (the holon's **Settings** page, then the page's
   name).
2. Click the list under **What the form asks**. The list itself opens the editor; it shows no
   button, only a pointer cursor. Each row names the question, its type and whether it is
   **Required**, **Optional** or **Always required**.
3. Edit a question's **Label**, **Help text** and **Required** box. A question marked
   **required** (labelled "Required (cannot be changed)") stays required.
4. Use **Move up** and **Move down** to reorder, and **Remove** to take a question off.
5. Choose **Save fields**. Nothing is saved until you do. **Cancel** drops your edits, and
   **Preview unsaved** opens the form as it would look, in a new tab. If an edit is invalid,
   the error shows and nothing changes.

**Options.** The built-in "How would you like to participate?" question can be relabelled and
takes its own options. Any question that offers a choice has a **Choices** box: one choice per
line as `value|Label`. The value is what is stored, so keep it once people have answered; the
label is what they see.

**Adding questions.** **Add blank custom question** adds a row above the buttons; give it a
label and a **Type**. The types are short text, long text, email address, web address, number,
date, a single tick box, pick one, and tick boxes where several can be picked. A question's key
is fixed once saved. **Add selected profile field** (or **Add … field** when only one is left)
adds a standard contact or profile field instead, stored in its usual place on the person or
membership. The **Submit button** box sets the button's text; blank means "Join".

**Where answers go.**

- "How would you like to participate?" is saved on the person's membership.
- Answers to added questions are kept on the membership, with the question's wording at the
  time.
- Every answer is also written into the sign-up note on the timeline.
