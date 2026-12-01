---
name: write-a-prompt
description: Interview someone and turn a real example into a reusable prompt for the METIS-pub prompt library. Use when asked to create a standard prompt, adapt a prompt to a new medium or task, or turn feedback on a draft into instructions for future work.
---

# Write a prompt

Read `prompts/README.md` for the library format and `research/2026-12-01-prompt-writing.md`
for the research and worked evaluation. These paths are relative to the repository root.

## Start with an example

Read the quote, draft, source notes, or before-and-after example the user supplied. Use it to
identify the decision the new prompt should guide. Search the library for the closest prompt and
name what you would borrow from it. Use the existing prompt as a reference and keep the new task
grounded in the user's example.

## Ask what you still need

Ask the relevant questions together, skipping anything the user has already answered.

- **The job.** Who will use the prompt, what will they give it, and what should it return?
  For writing, ask about the medium, audience, and author when they affect the result.
- **An example.** What real input should it handle, and what should the assistant do with that
  input? Ask for a short excerpt or typical scenario if they have not supplied one.
- **The boundary.** What may change, what must survive, and what mistake would make the output
  unusable? Ask for an example of a difficult call when the answer is unclear.

## Draft and check the new prompt

1. Use the library format. State the task and deliverable up front, then explain how to use
   the inputs, what to preserve, and how to handle missing information. For The Gathering's
   writing, pair it with `prompts/writing-standard.md` and keep the new prompt focused on its job.
2. Put a short example in the copyable block when it teaches a decision the assistant might
   otherwise miss. For a wording pass, show where to remove a hedge and where to keep uncertainty
   supported by the source.
3. Try it on a representative input and a case that exposes the likely mistake. Use a fresh
   example beyond the one in the prompt when available. Check the output against the user's
   criteria. When comparing variants, change one instruction or example at a time and keep the
   model and inputs the same. Say what you checked and whether you ran the comparison.
4. Save the new prompt as its own Markdown file and link it from the index. Show the user the
   prompt and the result of the check so they can decide what to tune next.
