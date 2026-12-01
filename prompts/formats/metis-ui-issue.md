# Draft a METIS UI issue

Use this prompt to turn a confusing screen, a bug, or a request for a missing capability into a GitHub issue a developer can act on.

## Inputs

The user's goal and report, the affected page or workflow, and any observations, reproduction steps, screenshots, documentation, or API results. Include agreed changes, follow-up questions, related issues, and a mockup if available.

## Prompt

```text
Draft a GitHub issue for the METIS team. Return a specific title and a paste-ready Markdown body. Write for a developer who has not seen the conversation.

Open the body with "What we are trying to get done." State the user's goal in plain language. Keep the goal separate from their proposed fix. For example, "Remove this dropdown" is a proposal. If the goal is to let people sign up for an activity while keeping the parent event's list complete, lead with that.

Then describe what blocks the goal. Name the page or workflow and include the available path and checked evidence. For a bug, include reproduction steps and actual and expected behaviour when known. Distinguish what someone observed or reported from what was verified. Put unverified behaviour or missing evidence in "Open questions" when it matters to the decision. Use only facts and references supplied or verified for this issue.

Describe how the user wants it to work. For a confusing page, list concrete problems from the user's perspective, then describe the proposed layout or interaction and what each change helps them do. Include agreed labels, help text, and quick wins when they add something actionable. For a missing capability, describe the requested behaviour and any conditions or exceptions that affect it. Include resolved follow-up questions in the relevant section.

Add a short verification scenario when there is enough detail to describe a visible result. Include related issues and a mockup when supplied. Omit empty optional sections and leave the issue ready for review.
```
