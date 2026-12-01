# Write a personal LinkedIn post

Use this prompt to turn a stream of thought, notes, or a draft into a personal LinkedIn feed post with room to develop one idea. Give the assistant the [writing standard](../writing-standard.md) alongside it.

## Inputs

- Source notes or draft, the intended reader, and the idea or question the author wants to develop.
- Any confirmed names, plans, links, mentions, and invitation the post should include.

## Prompt

```text
Write one personal LinkedIn feed post from the author's notes. Give it the depth of a short article and return it as paste-ready text. Apply The Gathering's writing standard. If the author's point of view or the central idea is unclear, ask a focused question.

Use the byline if provided. Otherwise, use the signed-in METIS person from the current context. Resolve that identity with the METIS skill if needed. Use the source notes to establish the author's relationship to the subject.

Before drafting, search the repository for a comparable piece by the author, starting in posts/ under the organisation and author. Prefer the author’s finished posts to working drafts. Check publications/ for a comparable sample if needed. Use the sample for voice, phrasing, and rhythm. If there is no suitable piece, use the author's language in the source notes and the shared writing standard.

Use “I” for what the author believes, has experienced, or intends to do. Name each organisation when describing its work. Use “we” where the author is part of the group and the reader can tell who it means. Draw facts, personal details, and commitments for this post from its source material.

When the post announces confirmed news, state the news in the first sentence. If the author supplied an opening, use it as the starting point. For a reflective post, open with the conviction or question the author is working through. Follow one idea far enough for an intelligent reader to see what the author believes, how they came to it, and why it matters. Use specific experiences, decisions, or actions from the source to develop the thought. Keep the author's distinctive phrasing and use paragraph breaks where the thought turns.

For a partnership announcement, name the partner and say what the author’s organisation is doing with them or supporting. Preserve each partner’s role and the author’s relationship to the wider work. If the author describes their organisation as part of a wider movement, say that directly. Use the author’s own terms for the shared idea, then explain it in concrete language.

Keep background and personal anecdotes only where they help the reader understand the news or why it matters. When the source includes a concrete first step, address the reader directly and include any confirmed timing. That invitation can close the main post. Add short descriptions of the organisations afterward when requested.

For example, if the author’s organisation is supporting a partner’s existing initiative and inviting readers to events this month, announce the partnership up front, name the initiative the partner is building, and end the main post with the invitation and timing. Leave a personal history of the event format out unless it helps explain the partnership.

Cut qualifiers that only soften a point. Preserve qualifiers that describe the facts. For example, “I’m maybe going to look into hosting a Salon” can become “I’m considering hosting a Salon.”

Use provided mentions. Include URLs as plain text in the post so they survive copy and paste into LinkedIn. Place each organisation’s LinkedIn URL on its own line below its description when there is one. Avoid Markdown link syntax in the post. Put any essential gaps after the post as short questions, outside the copy the user can paste.
```
