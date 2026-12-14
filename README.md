# Agent Trace Lab

**A small audit tool for a concrete agent failure: a write runs before its approval, or a retry runs after a successful write.**

The Python CLI reads synthetic JSONL traces and reports the exact lines that broke either rule. The sample scenario is a laptop reservation: one failure followed by a successful retry is fine; a second attempt after success is not.

[How it was built](docs/WALKTHROUGH.md) · [Five references](docs/REFERENCES.md) · [Python rules](trace_lab/audit.py) · [CI](.github/workflows/test.yml)

## How the audit works

![Agent Trace Lab flow: read events in order, track approval and success per run and action, and report the exact line when a write happened before approval or after success.](docs/agent-trace-flow.svg)

<details>
<summary>Detailed decision tree</summary>

```mermaid
flowchart LR
    A["JSONL trace"] --> B["Parse each event in file order"]
    B --> C["Track state per run + action"]
    C --> D{"Write event?"}
    D -- "No" --> E["Record request or approval"]
    D -- "Yes" --> F{"Approved already?"}
    F -- "No" --> G["Flag missing approval"]
    F -- "Yes" --> H{"A write already succeeded?"}
    G --> H
    H -- "Yes" --> I["Flag write after success"]
    H -- "No" --> J["Record outcome"]
```

</details>

A failed attempt leaves room for a retry. A success changes the state. Invalid and out-of-order events are reported before they can affect an approval decision.

## See both outcomes in 30 seconds

Run these from the repository root in macOS Terminal or any shell with Python 3.11+:

```sh
python3 -m trace_lab fixtures/clean.jsonl
python3 -m trace_lab fixtures/bad.jsonl
python3 -m unittest discover -s tests -v
```

The clean trace passes. The bad trace intentionally exits with code 1 and prints:

```text
FAIL | 4 events | 1 run | 2 findings
line 1: write_without_approval
line 4: write_after_success
```

Add `--json` for a structured report. Exit codes: `0` clean, `1` findings, `2` unreadable input or invalid CLI usage. The offline run uses the Python standard library only. It does not require a Claude login or an API key.

## What Claude Code adds

| Layer | What it does here |
| --- | --- |
| [Project instructions](CLAUDE.md) | Explain test commands, data boundaries, and how to plan and review a change. |
| [Trace-triage skill](.claude/skills/trace-triage/SKILL.md) | Run `/trace-triage bad` in Claude Code to walk through a known fixture and explain the findings. |
| [Post-edit hook](.claude/settings.json) | Runs tests after Claude writes to the lab's code, tests, or fixtures. It reports failures but does not undo edits. |
| [GitHub test workflow](.github/workflows/test.yml) | Runs the same tests on pushes to `main` and pull requests, without secrets. |
| [Manual Claude review](.github/workflows/claude-review.yml) | Optional review of trusted `main`, without edit or comment tools. It skips unless a maintainer separately configures an Anthropic API key. |

## What this does not prove

This checks what the log records; it does not grant approvals, enforce writes, verify a backend's side effects, or prove an action completed. It cannot detect the same real-world operation logged under two different action IDs. It uses synthetic examples, not production traces. It does not authorize real refunds or reservations.

The fixtures, CLI, tests, and hook are the offline demo. The live Claude CLI and API-backed review are optional integrations, not required for the results above.
