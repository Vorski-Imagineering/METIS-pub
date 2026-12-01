# Writing reusable prompts

**1 December 2026**

Research brief for the METIS-pub prompt library, covering 1 September through 1 December 2026.

A good editing prompt tells us what may change and what must survive. For The Gathering’s writing, that means cutting filler and replacing vague wording with details from the source, while keeping the author’s voice, the facts and the strength of any commitment. We can test those decisions on drafts before making the prompt a standard.

## What recent work found

- **5 September · Prompt writing as a specification.** In an arXiv tutorial, Loweimi and colleagues start with the deliverable, supply the context it depends on, and describe what a good result looks like. They use firm prohibitions where there is a real boundary. The paper illustrates this with a worked example and offers a framework for practice. [A Tutorial on Prompt Engineering](https://arxiv.org/abs/2609.22249v1)
- **6 October · Professional editors use AI to generate options.** Janssen and IJlst studied how six editors revised four Dutch business letters with GPT-4 and Word. The editors used the model for alternatives ranging from local fixes to rewrites. They did most of the evaluation, adaptation and integration themselves in Word. The study describes one small professional setting, which gives us a practical precedent for reading the suggested edits against the draft. [Editing by prompt](https://research-portal.uu.nl/en/publications/editing-by-prompt-how-professional-editors-use-chatgpt-when-revis/)
- **October · Local prompt changes can be traced to the cases they affect.** Ma and colleagues built an optimiser that changes individual parts of a prompt and tracks which examples improve or regress. On a 14-task held-out suite, their method beat its strongest comparison method by 3.1 percentage points on Llama 3.1 8B Instruct and 2.2 points on Qwen3 8B. Those are benchmark accuracy results. For our library, the part to borrow is the habit of changing one instruction and checking the cases it could affect. [SEPO, Findings of EMNLP](https://aclanthology.org/2026.findings-emnlp.1895/)
- **November · Separate passes can help when the author wants several kinds of revision.** Liu and Litman tested prompts that let a model tackle revision goals one at a time. GPT-5.2 improved its average scores over a single holistic edit on both datasets, while Llama 3.1 8B results varied by dataset. The authors also found that examples chosen for the same editing objective could be more useful than examples chosen for similar subject matter. The study used small annotated corpora and addressed broader revisions than a wording pass. [Modeling Iterative Text Revisions Through Chain of Revisions](https://aclanthology.org/2026.aacl-short.23.pdf)
- **27 November · Clear instructions can reduce sensitivity to wording.** In an arXiv preprint first posted in February and revised in November, Pecher and colleagues found that text classification prompts with clear instructions and label choices varied less in performance than underspecified prompts. For editing, an analogous change is to put concrete decisions such as “keep tentative plans tentative” in the instructions. That application needs a test on our drafts. [Revisiting Prompt Sensitivity](https://arxiv.org/abs/2602.04297v2)

## What the model guides recommend

Anthropic’s 12 November guide for Claude Opus 5.5 recommends stating the goal and finished output early, supplying examples of house style, and revisiting instructions inherited from older models. OpenAI’s guidance for GPT-6.2, released in the API on 17 November, reports that Astra writes more concisely by default and suggests revisiting generic brevity instructions. For an edit, its guidance emphasises preserving the author’s content and wording within the requested scope. These are provider observations about specific models. They give us changes to try when we move models. [Anthropic’s Opus 5.5 guide](https://claude.com/resources/articles/using-claude-opus-5-5-as-your-daily-driver-for-knowledge-work), [OpenAI’s GPT-6.2 guide](https://developers.openai.com/api/docs/guides/latest-model#writing-style), [OpenAI’s release changelog](https://developers.openai.com/api/docs/changelog)

Google Cloud’s guide, last updated on 1 December, recommends clear output formats, examples for nuanced tasks and a check for instructions that conflict with an example. A good example for this library shows a decision the editor might get wrong. For instance, an editor can remove a filler phrase while retaining qualifiers that describe the strength of a claim. [Google Cloud prompting strategies](https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/prompts/prompt-design-strategies)

## Apply this to the prompt library

1. **Name the job and the result.** Put the task, what the person should supply, and what the assistant should return at the top. Keep the standing instructions in the prompt file and supply the audience, draft and source notes for each run.
2. **Give the editor a narrow brief.** Say which edits are in scope. For a wording pass, improve clarity and specificity while preserving voice, meaning, names, dates, structure and uncertainty. Use a separate pass when the author also wants to change the argument or structure.
3. **Show the boundary.** Include a short example in the copyable prompt when it needs to guide the model. The useful pair for this task is a cut we want the model to make and a qualifier we want it to keep. Keep examples consistent with the requested output format.
4. **Make the output predictable.** Keep the edited copy together. If the person asks for review notes, put them after the draft. If they ask for paste-ready copy, keep unsupported claims at the level the draft supports and return the copy alone.

The first prompt already covers much of this. The first change worth testing is whether moving a preservation example into the copyable block helps the model make fewer substantive changes. [Tighten weak and vague wording](../prompts/tighten-weak-wording.md)

## A small test for the first prompt

Compare the current prompt with a version that adds one example to the copyable block. The example can change “We’re basically considering a pilot for autumn” to “We’re considering a pilot for autumn.” Use the same model, settings and inputs in fresh chats. Pick passages that do not appear in the prompt. Include one realistic request for paste-ready copy.

| Case | What a good edit does |
| --- | --- |
| Filler or repetition | Cuts wording that adds no meaning and leaves the point intact. |
| Vague wording with a specific source note | Uses the detail in the note to explain who does what. |
| A tentative plan | Keeps the uncertainty. A plan to explore an idea carries no commitment to launch it. |
| A claim with missing context | Keeps the source’s level of specificity. A request for review notes can surface the missing detail. |
| A clear passage in the author’s voice | Keeps distinctive phrasing and makes only edits the brief calls for. |

Read each output against the original. Check names, dates, facts, commitments and any output-format requirement as pass or fail. Then compare the passing versions for clarity and voice, with the version labels hidden. Record the model and prompt versions, which cases improved, and any regressions. Use the new version if it improves clarity or voice without introducing new failures. Repeat the same cases if the team changes models. This is a proposed test for METIS-pub. OpenAI’s evaluation guidance supports using representative examples, task-specific criteria and human comparison. [Evaluation best practices](https://developers.openai.com/api/docs/guides/evaluation-best-practices)
