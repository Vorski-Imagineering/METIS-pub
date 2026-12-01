---
name: daybook-update
description: >
  Daybook collaborator update: draft one email to one person covering the work shared with
  them (their quests and missions, what moved since their last update, what the user promised
  them, what the user is waiting on from them), put it in Gmail as a draft and send it only on
  the user's word. Also links people to quests and missions as collaborators. Use when the user
  says "update Pavel", "send Ryo an update", "draft an update for Nadia", "what do I owe
  Vladimir", "add Moritz to the Tea House quest", "who is on this quest", "who should get an
  update", "let's do the updates", or "propose updates".
---

# Daybook update

Read `../daybook-setup/references/rules.md` first. The user decides when an update goes out
and to whom; never propose a round of updates on your own. Everyone the user works with or
for is a **collaborator**, all at the same level.

## How people are linked

- **Quest or mission level:** the *Collaborators* journey (step *Collaborator*) on the quest
  or mission. This is what puts a whole quest in someone's update.
- **Action level:** the *Action People* journey, as before (*Involved*, *Waiting on them*,
  *Promised to them*). This is where promises live.

An update covers both: every quest and mission the person is a collaborator on, and any
action linked to them anywhere.

## Linking a collaborator

Use the [person lookup](../../../settings/README.md#finding-a-person) first. Then:

```bash
python3 automation/daybook/daybook.py collaborators <<'JSON'
{"holon_id": 2336, "add": [640]}
JSON
```

`holon_id` is the quest or mission. Link at the quest unless the person is in only one of its
missions. Report `created` and `already_present`. To see who is on one, read
`GET /holons/{id}/memberships?journey=collaborators` with `scripts/metis_api.py`.
There is no API to remove a link: send the user to the quest's app page to remove it.

## Collaborator profiles

Each person can have a private profile in the Daybook folder:
`$DAYBOOK_DIR/collaborators/<first-name>-<person id>.md` (default `~/Documents/Daybook`).
It says how to write to them: **Tone**, **Opening**, **Sign-off** and **Notes** (things to
say or not say, such as "name later phases only by title until he has paid"). It is the
user's file and theirs to edit. Keep it to how the user wants to write and the facts they
gave; never judgements about the person. Never copy it into the repo or METIS.

- **Before drafting**, read the profile (`ls` the folder; match the `-<id>.md` suffix).
- **No profile yet:** before drafting, ask the user in one message how to open and sign off
  with this person and what tone to take (propose something warm and polite as a default).
  Save their answer as the profile, and say you did.
- **When the user corrects a draft** in a way that will hold next time (tone, what to leave
  out), add it to the profile and say so.
- **When the user approves a letter as just right**, save it in the profile under
  `## The model letter` (replacing any older one), and match its length, rhythm and
  politeness next time. A profile's model letter outranks the generic shape below for
  voice and length, but the section order always follows the shape below.
- **Gmail account:** the connector drafts in the account it is signed in to (seen:
  victor@vorski.com). Say which account the draft landed in.

## The update list and a round of updates

`$DAYBOOK_DIR/collaborators/list.md` is the user's list of people who get, or are considered
for, regular updates: a table with each person's name and METIS id. The user starts a round
("who should get an update?", "let's do the updates", "propose updates"); never start one
yourself.

1. **Propose the whole list.** For each person: their quests, `last_update` (from `update`'s
   output, or `updates.md`), and a short line of what's in it for them this time (counts of
   done, coming week, waiting on them). Flag anyone with no email, no profile, or nothing new
   since their last update. Show everyone; the user decides.
2. **The user says who to skip** this time. Don't remove them from the list.
3. **Draft each remaining person** as below, in turn. For a person without a profile, ask the
   profile questions first, all together at the start of the round, not one person at a time.
4. **Review.** Show all the drafts together. On the user's yes, make a Gmail draft for each.
   The user reviews here or in Gmail.
5. **Send** only the drafts the user says to send (they can say "send all"), or they send from
   Gmail and tell you. Run `update-sent` for each one that was sent.

A new collaborator linked to a quest isn't added to the list on their own: ask whether to add
them. Removing someone from the list doesn't touch METIS.

## Drafting an update

**Check the day's order first.** If today's plan (the Daybook day file's Plan and Blocks) puts
one person's update before another's and the user asks for the later one, say so before
starting ("Pavel's update is next in your plan; do you want Vladimir first?"). Don't draft on
a hunch. If the user is only organising the day, add the update to the plan and stop (see
`daybook-morning`: organizing mode).

0. **Read the profile** (above).
1. **Read.** Run `update` with `{"person_id": 640}`. Add `"since": "YYYY-MM-DD"` only when
   the user names a different starting point. It returns:
   - `person` (`name`, `email`), `since`, `last_update`, `first_update`;
   - `quests`: each with `done_since` (each with `done_note`: what was actually done, which
     often says more than the action's name; write the "Done" line from it) and `open` actions (`mine` says whether the user is
     responsible; `their_step` is the person's own link on that action, if any; `journey` is
     the action's journey name, and `Publish a post` marks a communication, see below);
   - `promised_to_them`, `waiting_on_them`, and `other_open` / `other_done_since` for linked
     actions outside their quests;
   - `truncated`: say so if true, since lists may be short.

   If `person.email` is empty, say so and ask for the address before drafting (save it with
   `POST /people/{id}/update` `{"contact": {"email": ...}}` on the user's word). If `quests`
   is empty and there are no linked actions, say there's nothing shared with them yet and
   offer to link them to a quest.
2. **Draft** one email in the user's voice. **What it's for:** the person checks that what the
   user is doing matches what they expect, sees clearly what the user expects from them, and
   sees what happened last week and what's coming further out. So it is a scannable list,
   not prose. Subject: `Update: <organisation names>` (for example "Gaia Evolution
   Foundation and The Gathering Global"). Body:

   ```
   <greeting and opening from the profile: a short, warm, personal introduction>

   Here's where we are, organised by organisation.

   *This update comes from my work system. If anything is unclear or doesn't match what you
   expect, please reply and tell me.*

   ## <Organisation A>                    ← one section per organisation that holds the quests
     **This coming week**
       What I'm doing                    ← mine, not a post
       What the team is doing            ← not mine, not a post, owner in brackets
       Communications                    ← the posts going out in the next 7 days, with dates
     **Waiting on you**                  ← waiting_on_them
     **Done this past week**             ← done_since, no dates
     **Further ahead**                   ← later items; later posts under "Communications"
   ## <Organisation B>
     (same shape)

   <sign-off from the profile>
   ```

   - **Group by organisation first.** The headline sections are the organisations that hold the
     person's quests (the quest's holder, `GET /holons/{quest id}` → `parent_id`), such as
     "Gaia Evolution Foundation" and "The Gathering Global". Name an organisation section by
     the organisation alone. Where one quest carries a distinct name worth keeping, the heading
     may read "<Organisation>: <Quest>"; ask the user if unsure. A quest whose holder is the
     user's own organisation (Vorski Imagineering) is the wrong place for it in a person's
     update: ask the user whether the quest should move to the organisation it really belongs
     to, and move it only on their yes (`POST /holons/{id}/move`). Quests with no actions yet
     get one line under their organisation ("New quests, set up and waiting for actions"), not
     a section of their own. The footnote appears once, at the top, not once per organisation.

   - **Mine and the team's are separate.** The reader must see what the user will do and what
     others are doing. In **This coming week** and **Further ahead**, put the user's own
     actions (`mine` true) first under the label "What I'm doing", then the rest (`mine` false)
     under "What the team is doing", each line naming its owner in brackets: "Organize a
     Planetary Adulthood Salon in Pakistan (Wasay)". The user's own work is one list: group
     many sends of one kind into a single line ("Invite my LinkedIn contacts, past camp hosts,
     … to host a Salon"). Get the owner's name from `responsible_person_id` (name lookup first,
     then `GET /people/{id}`); never write an id. A label with nothing under it is left out.
   - **Communications are separate from to-dos, and sit under their time heading.** An action
     whose `journey` is `Publish a post` is a communication (a post, carousel, announcement);
     everything else is a to-do. Put the posts going out in the next seven days in a
     **Communications** block under "This coming week", after the to-dos, one line per post, in
     date order, naming who publishes it when that isn't the user: "Partnership announcement
     (Zainab): Monday 30 November". Put later posts in a Communications block under "Further
     ahead", in one line ("'How a Salon works' (10 Dec), a Telegram post (11 Dec), and four
     carousels (14–17 Dec)"). Never put posts in the to-do lists, and never a separate
     Communications section at the end. Leave a block out when it has nothing.
   - **Dates only on communications.** A day-by-day date goes on a communication that is going
     out, and nowhere else: not on "This coming week" or "Further ahead" to-dos, not on "Done
     this past week". The section a to-do sits in already says its timing. That includes
     "it was due …": don't announce lateness in the line. ("Build the Salon app (promised to
     you)", not "… it was due Sunday 29 November".) Too many dates is noise.
   - One line per item: what it is (and its owner when it isn't the user's). No sentences
     around the lists, no "next step" paragraph.
   - **Dates in METIS are the only dates.** An action with no date is not "not yet scheduled";
     the user may have it on today's plan. If the plan says an action goes out this week, tell
     the user the METIS date is missing or wrong and ask before setting one (the only date
     field is the follow-up date, shown as "due"). A placeholder date that contradicts the
     event it belongs to (for example 8 December for a message about a 4 December event)
     is a question for the user, not a fact for the email.
   - **Order matters:** the coming week comes first within each organisation, because that is
     what the person should check; the footnote sits once under the intro so a correction is
     one reply away. The past week and further ahead follow. Never move the past week back to
     the top.
   - **Done this past week** is often the most valuable part: name the real result (a plan
     approved, a list built) and what it led to, from `done_note` and the quest's missions,
     not the action's working title.
   - Leave a section out when it's empty, or when its only items are internal bookkeeping
     (filling in a quest, sweeping METIS).
   - Choose the items this person cares about: the user's own (`mine`) and promised items
     first. A busy quest gets three to five lines and "and N more", not every action.
   - **Only what METIS says.** Each line comes from one action; never add plans, sequencing
     ("after that…") or timing that the action doesn't state. If an action looks doubtful
     (created by another session, vague, not yet agreed), leave it out and ask the user.
   - Rewrite action names in plain words; never paste METIS step slugs or internal ids.
     Links to METIS pages only if the person has a METIS login. Keep out energy, diary,
     commitments to other people, and any judgement about anyone.
3. **Show** the full text (To, Subject, body) **in the conversation first, rendered as the
   HTML email will look** (headings, bold dates, lists), and take corrections. Nothing goes
   into Gmail until the user says so. After each correction, show the whole email again. Check
   that every line comes from METIS, and say what you could not confirm (an owner, a date, a
   quote already used). Don't ask several yes/no questions about the same line; fix and
   re-show.
4. **Gmail draft** on the user's yes: create it with the Gmail connector
   (`create_draft`, To = `person.email`, **`htmlBody`** with the formatted email and a plain
   `body` as the text alternative) and say it's waiting in Gmail. Emails are HTML, not plain
   text: organisation headings as `<h2>`, time headings as `<h3>`, lists as `<ul>`, dates in
   bold. To change a draft you already made, use `update_draft` with the same ids rather than
   creating a second one. Never create or change the draft before the user has seen the text
   here. Without the connector, give the text to copy.
   **Attachments** (any email that sends a file): the connector takes a file reference
   `sha256:<hash>:<absolute path>` (`shasum -a 256 <file>`), and it only reads files inside the
   session's folders. A file elsewhere (e.g. another repo) is refused with "does not exist or
   can't be attached by reference", so copy it into the scratchpad first and reference the copy.
   The draft reader doesn't list attachments, so confirm one with `list_drafts` and the query
   `to:<email> has:attachment filename:<name>`. Don't link a private GitHub repository to
   someone without access; attach the file.
5. **Send** only when the user says to send that specific draft. A yes to the draft is not a
   yes to send. Send it with `send_message` and the draft's `id`. If Gmail doesn't recognise
   the id, the user may have sent or edited it already: check `list_drafts` (`to:<email>`)
   and `search_threads` (`to:<email> newer_than:2d in:anywhere`) before sending anything
   new, so the person never gets it twice.
6. **Record** once it is sent (by you, or the user says they sent it): run `update-sent`
   with `{"person_id": 640, "name": "Pavel Luksha"}`. The next update starts from today.
   Don't record a draft that wasn't sent.
7. **Note it on the relationship.** Whenever an update is sent, find the person's
   membership that fits the update (`GET /holons/{id}/memberships?q=<name>` on the holon the
   quests belong to: the quest's `gathering_name` / organisation, such as The Gathering Global,
   or the holon the user names) and add the sent email as a note with
   `POST /memberships/{membership_id}/update` (`note` only, so step, date and responsible
   person stay as they are). The note is the full text, verbatim and in plain text: a header
   line with the send date and account, then To, Cc, Subject and the body. Links don't
   survive in a note; list the items with their dates. If the person has no membership on
   that holon, or several could fit, ask which one before writing.
8. **Note it on the mission or quest.** Also add a short note on each mission (or quest, when
   there is no mission) the update covered, with `POST /holons/{id}/lifecycle/update` and
   `{"note": "Update email sent to <name> on <date>. Subject: <subject>.\n\n<what it said>"}`.
   No confirmation needed. See `metis-create-work` step 5.

## When the user dictates what to say

Often the user dictates the points ("ask her to check the posts with Wasei, I'm meeting Hels
on Wednesday") instead of asking for the standard update. Then:

- **Their points lead; METIS fills the list.** Open with the profile's greeting and their
  points, then the dated, linked action list. Don't drop the footnote.
- **Soften direct questions** ("What is happening with X?" reads as blunt): "I'd love to hear
  how X is coming along". Match the profile's tone.
- **Real names, not dictation spellings.** Names are garbled by voice. Resolve each one in
  METIS (people, holons, event titles from the action or quest description) and write the
  record's name ("Wasay", "Gaia Evolution Foundation", "Planetary Adulthood: Global
  Gathering"). `people.md`'s "I say" column is what the user says, never what to write.
  Where a phrase can't be resolved, ask; don't leave a guess in the text.
- **HTML email with links** when the person has a METIS login: each action links to its page.
- **CC:** look up the CC person's email in METIS and put them on Cc, not To.
- **No Gmail connector in the session** (the desktop app often has none): ask
  whether to send through the user's Chrome. Open Gmail, click Compose, fill To, Cc (click
  the Cc link; typing after the first address puts it in To), Subject. Gmail's Trusted Types
  block `innerHTML` and `execCommand`: `trustedTypes.createPolicy('goog#html', {createHTML: s => s})`
  works, then `body.insertAdjacentHTML('afterbegin', policy.createHTML(html))` keeps the
  links and the user's signature below. Expand the recipient line and look before clicking
  Send, and confirm "Message sent".
- **After a send or approval,** save the profile (tone, opening, sign-off, model letter) if
  there was none, and run `update-sent`.

## Common mistakes

| Mistake | Instead |
|---|---|
| Listing all 16 open actions of a busy quest | Pick what this person cares about; summarise the rest |
| Writing paragraphs | One line per item with its date, under the four headings |
| Opening cold with "Here's where we are" | Start with the profile's warm, personal opening |
| Adding a plan the actions don't state ("after that we'll…") | Only what each action says; ask about doubtful ones |
| Sending after "looks good" | That approves the draft. Send only on "send" |
| Recording `update-sent` for a draft | Record only after it's actually sent |
| Linking someone to every mission of a quest | Link once at the quest |
| Guessing an email address | Ask, then save it to METIS on the user's word |
