# Shared workflow architecture

METIS-pub maintains each workflow once and exposes it through Codex and Claude Code.
This document is for contributors adding capabilities, fixing workflows, or packaging them
as plugins. It defines the architecture and records the work still needed to enforce it.

## One implementation, two entry points

A workflow describes the task: its inputs, decisions, operations, verification and result.
A client adapter explains how that client's tools carry out those operations. Business rules,
API handling and reusable scripts belong in the shared implementation.

```mermaid
flowchart TD
    C[Codex skill discovery] --> CA[.agents/skills adapters]
    L[Claude Code skill discovery] --> LA[.claude/skills adapters]
    LC[Claude slash commands] --> LA
    CA --> W[Shared workflows in automation/]
    LA --> W
    W --> R[Shared references and rules]
    W --> S[Shared scripts in automation/ or scripts/]
    CA --> CT[Codex connectors and browser tools]
    LA --> LT[Claude connectors and browser tools]
    S --> API[Service APIs]
```

Both adapters read the same workflow. Neither client needs to read the other client's
instructions. Connector differences are handled at the adapter boundary.

## What “plugin” means here

The repository currently exposes project skills, commands and hooks. This architecture does
not assume that the repository is already an installable marketplace plugin. Third-party
plugins supply connectors or other tools; they are dependencies, not copies of our workflows.

If we package these capabilities as installable plugins, each client may need its own
manifest and installation layout. Those packages must include the same shared sources and
resolve their references from the installed location. Packaging must not introduce a second
maintained copy of the workflow. Generated copies are build outputs and must never be edited
as independent sources. Package installation and discovery need their own smoke checks.

Installing a connector in one client does not establish that it is installed, authenticated
or permitted in the other. Each adapter discovers its own available capabilities.

## Ownership and locations

| Content | Maintained location | Rule |
|---|---|---|
| Repository-wide instructions | `AGENTS.md` | Claude imports these through `CLAUDE.md`. |
| Workflow steps | `automation/<module>/workflows/<name>.md` | One source for both clients. An existing module document may serve as the source. |
| Shared references and domain rules | `automation/<module>/` | No dependence on either client's instruction directory. |
| Reusable executable code | `scripts/` or `automation/<module>/` | Runs independently of the client that invokes it. |
| Codex discovery and tool mapping | `.agents/skills/<name>/SKILL.md` | Thin adapter to the shared source. |
| Claude discovery and tool mapping | `.claude/skills/<name>/SKILL.md` | Thin adapter to the same source. |
| Claude command aliases | `.claude/commands/` | Route to the shared workflow and relevant adapter; contain only invocation-specific guidance. |
| Startup configuration | `.codex/hooks.json`, `.claude/settings.json` | Client-specific configuration invokes shared startup code. |
| Personal preferences and people | Git-ignored `settings/` | Shared local data, managed through `scripts/settings.py`. |
| Credentials | Local `.env` or the connector's credential store | Read inside the client process; never print or embed in instructions. |

Two small discovery headers are acceptable duplication at the client boundary. Their `name`
and `description` must agree, and CI checks them. Workflow steps, examples and business rules
must not be copied into those headers or adapter bodies.

## Discovery contract

Every reusable capability must have a skill of the same name in both client directories.
Descriptions must explain the task and ordinary phrases that should select it. A Claude-only
slash command is not sufficient discovery for a capability intended for both clients.

Each skill body begins with a link to the shared source, for example:

```markdown
Follow the [shared workflow](../../../automation/daybook/workflows/daybook-morning.md).
```

The remainder contains only client-specific discovery, connector operations and UI behavior.
For example, the Codex adapter can describe searching available tool metadata for Calendar;
the Claude adapter can describe using ToolSearch. The shared workflow says which calendar
information is needed and what to do with it.

“Shows in both clients” means the capability has a discoverable entry point in each client's
normal skill mechanism. It does not require the two applications to display identical menus.
Explicit invocation and a natural-language request must both be checked in each client.

## Execution contract

For every external operation, the shared workflow defines the required capability, inputs,
expected result and verification. Each adapter maps that contract to available tools.

1. Discover the client's connector and its actual supported operations.
2. Use the connector-first and browser rules from the repository instructions.
3. If an operation is unavailable, use a documented, authorized fallback. Otherwise explain
   the missing capability and the setup or user action needed to continue.
4. Verify the resulting state before reporting completion. Exercise writes with fixtures in
   automated checks; perform live writes only within the user's authorization.

Adapters must preserve the same task meaning: the same field rules, decisions, authorization
boundaries and completion criteria. Different tool calls are expected. Different business
rules are drift.

The skill must remain discoverable even when a connector is missing. It should report a
specific dependency rather than disappear or pretend that the operation succeeded. We can
enforce repository coverage; we cannot guarantee service availability, credentials or
permissions on every installation.

## Changing or adding a capability

Follow the [contributor guide](../../CONTRIBUTING.md#shared-workflows-and-client-entry-points)
for the editing procedure and test commands. A complete change updates the shared source,
both adapters, any command aliases, and relevant verification together.

Fix a domain error in the shared workflow or code. Fix a tool-discovery error in the affected
adapter. Keep lessons reusable at the layer that owns them. Do not copy a fix into two workflow
bodies or make one client's adapter depend on the other.

Documentation is maintained once in Markdown. This page publishes through the existing docs
build; there is no separate maintained HTML architecture document.

## Verification and enforcement

The Shared workflows CI job currently runs the shared scripts and Daybook test suites.
`test_shared_workflows.py` checks that paired skills and recognized shared workflows have
both adapters, identical discovery metadata, a valid shared source and matching targets.

The full architecture requires the following coverage:

| Check | Current status | Required outcome |
|---|---|---|
| Paired skill metadata and source links | Enforced for recognized shared workflows | Both clients select the same maintained workflow. |
| All reusable capabilities have both entries | Incomplete | A new unpaired skill fails CI; explicitly client-specific infrastructure is reviewed separately. |
| No shared source depends on client instructions | Repository rule; not comprehensively checked | Validate source references and catch dependencies on `.claude/` or `.agents/`. |
| Adapter bodies contain no duplicated workflow logic | Review responsibility | Keep adapters small; review behavior changes at their shared source. |
| Command aliases and supporting links resolve | Not comprehensively checked | Validate aliases and references as part of CI. |
| Shared code behavior | Existing fixture/unit suites | Verify meaningful results, including failure handling. |
| Discovery and connector execution | Requires live client checks | Test explicit invocation and ordinary requests in both clients, recording unavailable dependencies. |
| Installable plugin packaging | Future packaging work | Validate installed paths and discovery independently in each client. |

Passing structural tests is evidence of consistent wiring, not proof that a live browser or
connector flow works. A release or migration report must distinguish automated checks from
live checks and state what could not be exercised.

## Migration status

The repository audit on 3 December 2026 found 23 Codex skills paired with Claude skills and
11 additional Claude-only skills:

- `auto-message-gogogo`
- `coherence`
- `gathering-camp`
- `gathering-create`
- `google-sheets`
- `holon-outreach`
- `linkedin-automation`
- `linkedin-newest-connections`
- `metis-admin`
- `ui-proposal`
- `wrap-up`

This is a dated migration baseline, not a second skill registry. The entry-point directories
are the inventory. Several legacy skills still contain reusable instructions or scripts
inside `.claude/`; those must move to shared locations, with both adapters referencing them.
The legacy Google Sheets route also needs alignment with the connector-first policy.

The migration is complete when every reusable capability has both entry points, shared logic
has one maintained home, CI rejects missing coverage and broken dependencies, and both
clients have been exercised through their normal discovery paths. Until then, the core
architecture is in place but full client parity remains unfinished work.
