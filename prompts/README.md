# Standard prompts

Reusable instructions for people and agents writing and editing in METIS-pub. For The Gathering's writing, give the assistant the [writing standard](writing-standard.md), the prompt that fits the job, and the source material. You can share the files or paste their prompt blocks.

Use the `write` skill to choose a prompt, talk through your ideas, and get a draft.

| Prompt | When to use it |
| --- | --- |
| [Article](formats/article.md) | Develop an argument, story, or announcement for a website, publication, or long-form LinkedIn article. |
| [LinkedIn post](formats/linkedin-post.md) | Write for the feed from a named author or organisation. |
| [Personal LinkedIn post](formats/personal-linkedin-post.md) | Develop one idea from an author's point of view in a feed post with the depth of a short article. |
| [Personal LinkedIn invitation](formats/personal-linkedin-invitation.md) | Invite one person to attend, host, or take part via a LinkedIn direct message. |
| [Email invitation](formats/email-invitation.md) | Invite someone to attend, host, or take part, with a clear next step. |
| [YouTube description](formats/youtube-description.md) | Describe a recorded conversation or talk using the transcript and verified details. |
| [METIS UI issue](formats/metis-ui-issue.md) | Draft a GitHub issue for a confusing screen, bug, or missing capability. |
| [Tighten weak and vague wording](tighten-weak-wording.md) | Review an article, post, or other draft for filler, imprecise language, and repetition while preserving the author's voice and meaning. |

## How to write a prompt

Use the `write-a-prompt` skill to turn a real example and a desired outcome into a new prompt. Look for an existing prompt with a similar job and borrow the parts that fit.

- Give each prompt a short title, a sentence on when to use it, an **Inputs** section, and a **Prompt** section with a copyable text block. Put prompts for specific formats in `formats/`.
- In the prompt block, state the task and deliverable, explain how to use the inputs, and set the limits that matter. Include an example in the block when it helps the assistant make a difficult decision.
- Try the prompt on a representative input and a case that exposes a likely mistake. Check the result against what the user asked for, then add the prompt to the index. The [research brief](../research/2026-12-01-prompt-writing.md) shows a worked approach to comparing versions.
