---
name: ui-proposal
description: >
  Use this for ANY complaint, question or wish about how METIS looks or behaves, and for
  anything that should become a GitHub issue. Trigger broadly, on casual wording from
  non-technical users: "file an issue", "create a bug", "report a bug", "log a request",
  "feature request", "I want this to work differently", "this should work another way",
  "I don't understand this", "what does this mean", "this is confusing", "this makes no sense",
  "this is stupid", "why is it like this", "there's no option here", "this doesn't work",
  "make this make sense", "tell the developers", "remove this or fix it", "add an info box".
  It explains the page if asked, writes the problems and proposed fixes, optionally with an
  HTML mockup, and once the user says go files the issue on Vorski-Imagineering/METIS-pub
  with `gh`. METIS bugs and ideas go to that GitHub repo, never into the in-app "Report a
  Bug" form and never opened in the browser unless the user asks.
---

# UI improvement proposal → GitHub issue

The user points at a METIS page or setting that is confusing, broken, or should work
differently. Many are casual users, so take plain wording at face value: "I don't
understand this" is a request to explain it and, if the page itself is the problem, to
propose a fix. This skill turns that into a proposal a developer can act on: **look →
problems → solutions → (mockup) → user approves → file the issue.** Never skip to
filing; the issue is the last step and only happens on the user's go-ahead (when the user
has already said "file it", that is the go-ahead).

**Where it goes:** a GitHub issue on `Vorski-Imagineering/METIS-pub` through `gh`. Do not
use METIS's `/report/` form or any other browser flow for this. Before writing, search
open issues for the same topic (`gh issue list --repo Vorski-Imagineering/METIS-pub
--state all --search "<words>"`) and name the nearest ones in the issue as "related, not
duplicates", or comment on an existing issue if it already covers the point.

If you have already seen the page this session, don't reopen it: reuse what you saw.

## 0. Start with the user's goal, before any fix

Every issue opens with **what the user is trying to get done**, in their own words and
real names (the event, the people, the outcome), and only then what blocks them. Do this
first, even when the user starts with a complaint about one control.

1. Say the goal back in one or two sentences ("You want people to sign up to the tree
   planting itself, and still see everyone for Zibreira in one place.") and ask only if it
   is unclear. A casual user may not have said the goal; infer it from the conversation
   and confirm in a line.
2. Separate the goal from the fix they first suggested. Their suggestion ("remove this
   dropdown") goes under "How we would like it to work", the goal goes first.
3. Write the issue so a developer who has never seen this conversation understands the
   goal before reading any solution. Proposals come after, and each should say which part
   of the goal it serves.

## 1. Look at the page yourself

Don't propose from the URL alone.

- `app.the-gathering.earth` needs the user's login, so use the Chrome connector
  (`mcp__claude-in-chrome__*`): load the tools in one `ToolSearch`, `navigate`,
  then `computer` screenshot **and** `get_page_text` in one `browser_batch`.
  Scroll if the page is long. Close your tab when done.
- If the user is not signed in, ask them to sign in in that tab; never enter
  credentials.
- For behaviour you can't see (what a setting does, where data goes), check
  `docs-pub/` first (`Grep`). If the docs don't say, write it as an assumption
  for the developer to confirm, never as fact.

## 2. Problem statements

A numbered list, each one concrete and tied to something on the page. Write them
from a **regular user's** point of view. Things to check for:

| Look for | Example |
|---|---|
| Internal jargon or raw codes shown to users | "Holon", `join_holon`, `multi_select`, "Journey diagnostics" |
| No clear actions on a "settings" page | No Edit / Copy / Preview buttons |
| The most useful thing buried | Share link shown as a relative path, no copy button |
| The same setting shown twice | Same journey in two sections |
| Empty "—" rows with no reason given | Unused fields that depend on another setting |
| Flat hierarchy | Every section the same weight; the key fact in the smallest text |
| Unexplained badges or states | "locked" with no tooltip |

Include any problems the user names themselves.

## 3. Solutions

- **A proposed layout**: sections in order of what the user needs first, each
  with a plain heading phrased as an outcome ("What happens when someone signs
  up", not "Journey config").
- **Info boxes**: give the actual copy, 1–2 sentences each, written as outcomes
  ("people who sign up will…"), not configuration ("membership journey = …").
  One per section; a dismissible "how to read this page" box for first-timers.
- **Advanced / technical details** collapsed at the bottom, not deleted.
- **Quick wins**: 3–5 small changes in case the full redesign is too much.

Answer follow-up "what if…" questions (e.g. "what if someone changes the
journey?", "where do new form answers go?") as part of the proposal: describe
the flow, the warning or info text the user would see, and who is allowed to do
it. These answers go into the issue too.

## 4. Mockup (offer it, don't force it)

After the solutions, offer a visual mockup. If the user wants one:

- Ask whether to match the **current METIS look** (cream `#f6f5f0` background,
  white cards, olive `#5b6824` accents, small grey labels, Inter) or use a design
  system. Matching METIS is the usual choice: it reads as a drop-in replacement.
- For viewing, an Artifact is fine. **For the issue, always also produce one
  standalone `.html` file** (inline CSS, plain JS, no build step, works at phone
  width) in the scratchpad: that is what goes into the issue.
- No invented data: unknown numbers are `[PLACEHOLDERS]`. Add a one-line note at
  the top saying it's a static mockup.
- Reflect every agreed change in the HTML, including answers to follow-up
  questions (e.g. a "Change journey" link, a "Saved to" column).

## 5. Wait for the user to be happy

Ask whether they want changes or are ready to file. When they say file it,
confirm the repo, title, and verified GitHub assignee in one line. Ask who to
assign if they haven't said. Resolve the assignee using step 6 before filing.

## 6. File the issue

### GitHub CLI check: ask before installing

```bash
gh --version
```

On Windows a freshly installed `gh` is not on the current shell's PATH; also try
`"C:\Program Files\GitHub CLI\gh.exe" --version` before concluding it's missing.

**If `gh` is missing, ask the user whether to install it.** Don't install
without a yes, and don't fall back to filling GitHub's web form unless they
prefer that. On a yes:

| OS | Command |
|---|---|
| Windows | `winget install --id GitHub.cli -e --source winget --accept-source-agreements --accept-package-agreements --silent` |
| macOS | `brew install gh` |
| Linux | see https://github.com/cli/cli/blob/trunk/docs/install_linux.md |

Then check `gh auth status`. If not logged in, start
`gh auth login --hostname github.com --git-protocol https --web` **in the user's
Terminal panel** (`mcp__terminal__run_in_terminal`); it's interactive. Tell
them to press Y for "Authenticate Git", copy the one-time code, and approve in
the browser. Wait for them to say it's done, then re-run `gh auth status`.

### Create it

- Repo: `Vorski-Imagineering/METIS-pub` (its README says METIS issues go there).
- For “assign it to me,” use the signed-in GitHub login from
  `gh api --hostname github.com user --jq '.login'`. For a person named without a
  GitHub handle, follow the [private people lookup](../../../settings/README.md#finding-a-person)
  first. If you still lack a confirmed GitHub handle, ask for it.
- Verify the login is assignable with
  `gh api --hostname github.com repos/Vorski-Imagineering/METIS-pub/assignees --paginate --jq '.[].login'`.
  If the login is missing from the list, ask for an eligible assignee.
- Write the body to a file in the scratchpad and pass `--body-file`. Never put
  it in a command-line argument.
- **GitHub rejects `.html` attachments**, so embed the mockup in the body:

  ````markdown
  <details>
  <summary>page-name-redesign.html</summary>

  ```html
  …full file…
  ```

  </details>
  ````

  Build the merged body with a script that reads both files. The body limit is
  65,536 characters. If it is over, put the HTML in a secret gist
  (`gh gist create file.html`) and link it instead.
- `gh issue create --repo Vorski-Imagineering/METIS-pub --title "…" --body-file <file> --assignee <login>`

### Verify

Read it back and check the title, assignee, body length and that the body ends
with the mockup's `</html>`. In PowerShell, parse with `ConvertFrom-Json`.
Don't use `--jq` with strings that contain `<` or quotes, because PowerShell
quoting breaks them. Then give the user the issue link.

## Issue body template

For a missing capability ("I want it to work differently") use this order: **What we are
trying to get done** → **What blocks us today** (what you checked, with the endpoint,
page or class) → **How we would like it to work** (numbered) → **Open questions** (to
confirm) → **Related issues** → **Mockup** (or "None"). Example: #959.

For a confusing page use the template below, and put the goal first.

```markdown
## What we are trying to get done
<the user's goal in plain words, with the real names involved>

## Problem
The <page name> page (`<path>`) is hard to understand for a regular user:
1. **<problem>.** <one-line detail>
…

## Proposed layout (see mockup below)
1. **<section>:** <what it shows, what it does>
…
Info box style: <one line>

### Quick wins if a full redesign is too much
- …

## <Each follow-up question answered, as its own section>
…*(Please confirm this matches current behaviour.)* where it's an assumption.

## Mockup
Standalone static HTML with no real data (placeholders are in `[BRACKETS]`).
Save it as `<name>.html` and open it in a browser.
<details>…</details>
```

## Red flags

| Thought | Reality |
|---|---|
| "I'll file it now, they liked the ideas" | Filing waits for an explicit go-ahead. |
| "gh isn't there, I'll just use the browser form" | Ask to install `gh` first; the browser form is a fallback only if they prefer it. |
| "I'll attach the .html file" | GitHub refuses it. Embed it in `<details>` or use a gist. |
| Stating how the backend works from a guess | Check `docs-pub/`; otherwise mark it as an assumption to confirm. |
| Mockup with made-up counts or names | Use `[PLACEHOLDERS]` instead. |
| An assignee named in the issue body | Use the verified login with `--assignee`. |
