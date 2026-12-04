# Claude Code instructions

@AGENTS.md

See [Contributing](CONTRIBUTING.md#shared-workflows-and-client-entry-points) when adding or
changing a skill or slash command.

## Session startup

A `SessionStart` hook (in `.claude/settings.json`) runs `scripts/session-start.py`. It shows the
user a "THE GATHERING" banner, a short welcome with one skill picked at random from the repo
(two-line description), and the git sync status, and puts the same into your context. It does not
load the METIS worklist. If `origin/main` has new commits, the context also says so.

Some apps (e.g. the desktop app) run the hook but don't display its `systemMessage`, so the user
never sees the banner. `/metis-worklist` prints the METIS worklist report on demand
(`scripts/session-start.py --markdown`, as linked tables; `/metis-worklist 10` or `all` for more rows).

## Writing

When asked to write an article, post, invitation, or similar piece, use the `write` skill. It
searches the [prompt library](prompts/README.md) before drafting. If there is no exact match,
it suggests the closest prompt and how to adapt it, or proposes creating one.

## Skill learning process

Use `superpowers:writing-skills` when applying the shared skill-improvement rule in Claude Code.

## Browser automation

### Google Docs, Drive, Calendar and Sheets: connector first

Use ToolSearch for "drive", "calendar", "sheets" or "docs" to find the connector tools called
for by the shared rule. Keep these pages out of `WebFetch` and `WebSearch`.

### Getting more than 1000 characters out of a page

`javascript_tool` silently truncates its **return value at exactly 1000 characters** — 1000
arrives intact, 1001 loses its last character to `[TRUNCATED]`, and no error is raised. The
cap is per call (each `browser_batch` item gets its own budget) and specific to that tool —
`Bash` and `Read` are unaffected.

**All of the above is measured, not documented.** A search of the official Claude Code and
Claude in Chrome docs found no mention of a `javascript_tool` output limit, and no setting to
raise it. The documented MCP result cap is a different, far larger layer —
`MAX_MCP_OUTPUT_TOKENS`, default 25,000 *tokens* (~100k chars) — so it is not what's biting
here; the 1000-char cut happens well inside that budget, in the Chrome MCP server itself.
Being undocumented, it may change without notice: if bulk extraction starts behaving oddly,
re-measure the boundary before trusting these numbers.

**Don't solve this by slicing the data into many `javascript_tool` calls.** `get_page_text`
has no such cap (measured intact at 11,211 characters). For any bulk extraction:

1. `javascript_tool` — do the work, store the result on `window`, return only a short receipt
   (counts, status flags) that comfortably fits 1000 characters.
2. `javascript_tool` — serialise the result into the DOM. `get_page_text` prefers `<article>`,
   so replacing the body with a single `<article>` makes it pick your payload over the site's
   own content. Use `textContent`, never `innerHTML`, since scraped page text is untrusted
   input and must not be parsed as markup. End the payload with a sentinel.
3. `get_page_text` — one call returns everything. Check the sentinel arrived; if it's missing,
   the payload was cut and the data is incomplete.

That is a constant 3 calls at any size, instead of one per ~900 characters. Do step 2 only
after the work is finished, since it destroys the rendered page (harmless — the data is
already in `window`, and the page can be reloaded).

Two further guards replace a `javascript_tool` return value **wholesale**, not trimmed:
returning cookies or query strings yields `[BLOCKED: Cookie/query string data]`, and a long
run of repeated characters yields `[BLOCKED: Base64 encoded data]`. Always `.split('?')[0]` a
URL before returning it.
