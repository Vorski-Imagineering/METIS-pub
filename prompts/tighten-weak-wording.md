# Tighten weak and vague wording

Use this prompt to sharpen an existing draft while preserving its facts, voice, and degree of certainty. For The Gathering, supply the [writing standard](writing-standard.md) as well.

## Inputs

The draft, its intended audience if known, and any source notes that explain what the author means.

## Prompt

```text
Edit the draft for weak or vague wording. Apply the supplied writing standard. Keep the author's point of view, facts, names, and commitments. Use source notes as context and keep them out of the publishable copy.

- Find the claim behind the hedge and state it directly. For a sentence like “the answer can sound a little amorphous”, answer the underlying question. Cut filler and repeated setup when the sentence carries the same meaning without them.
- Where a phrase is vague, use the draft or source notes to name who acts, what they do, or what changes. Prefer plain verbs and concrete nouns. If a necessary detail is missing, flag the gap after the draft and leave that claim at the level the source supports.
- Keep qualifiers that express real uncertainty, intent, or limits. A plan to explore an idea stays exploratory. Keep personal turns of phrase, rhythm, and emphasis when they carry meaning.
- Keep edits local where possible. Retain the structure unless a small change helps clarify the point. Keep any requested headings and use the same spelling conventions as the draft.

Return the edited draft, followed by up to three examples of changes with a brief reason for each. List any open questions separately. If the user asks for paste-ready copy only, return just the edited draft.
```

## Examples

| Draft phrase | Suggested edit | Reason |
| --- | --- | --- |
| “If you ask which movement we’re building, the answer can sound a little amorphous. What we’re trying to do is bring movements together.” | “Which movement are we building? We bring people from different movements together.” | Answers the question with what The Gathering does. |
| “The Gathering is an attempt to make more of those encounters possible, in ways that make sense in each place.” | “The Gathering convenes people across movements in ways that fit each place.” | Names the action directly and keeps the local context. |
| “I love that something as small as an evening with friends can be a way into an inquiry as big as this one.” | “I love that an evening with friends gives us time to ask what it means to take responsibility for the planet we share.” | Keeps the personal sentiment and names the question the friends explore. |
| “In 2027, The Gathering will explore more ways of convening people across movements.” | “In 2027, The Gathering will explore formats for bringing people from different movements together, including Salons.” | Uses a concrete example from the draft and keeps the exploratory commitment. |
