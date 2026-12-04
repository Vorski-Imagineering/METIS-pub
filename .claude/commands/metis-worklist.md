---
description: "Show the METIS worklist report: git sync status and your overdue, due-today and upcoming items, then the day dashboard"
argument-hint: "[N|all]  rows per section (default 5)"
allowed-tools: Bash(python3:*), Bash(py:*), Bash(PYTHONIOENCODING=utf-8 py:*), Bash(git rev-parse:*), Bash(git pull:*)
---

Follow the [shared workflow](../../automation/metis/workflows/metis-worklist.md).

Treat `$ARGUMENTS` as the row count. If it is invalid, explain that the accepted values
are a positive integer or `all` and use the default. Return the full report as Markdown.
