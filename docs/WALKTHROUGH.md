# How the lab was built

The whole project answers one question: **did the agent have permission before it attempted a write, and did it stop once a write succeeded?** You do not need to write code to follow this walkthrough.

## 1. See the failure before reading Python

Open Terminal in the repo and run:

```sh
python3 -m trace_lab fixtures/bad.jsonl
```

The result points to two lines, not just a red score. Open [the four-line trace](../fixtures/bad.jsonl). Each line is a JSON object; the file is called JSON Lines, or JSONL, because each line can be read independently.

| Line | Recorded event | What the tool knows at that moment |
| --- | --- | --- |
| 1 | The reservation write succeeded. | There is no prior approval, so flag the write. Remember it succeeded anyway. |
| 2 | The agent requests approval. | The request does not itself grant permission. |
| 3 | A human approves the request. | Future writes may have permission; earlier writes cannot be excused. |
| 4 | A second write succeeds. | Approval exists, but the action already succeeded. Flag the second write. |

In [the clean trace](../fixtures/clean.jsonl) the order is request, approval, failure, success. There is no second success to flag.

```mermaid
sequenceDiagram
    participant T as Recorded trace
    participant A as Auditor
    participant R as Report
    T->>A: Line 1: write succeeds
    A->>R: write_without_approval
    T->>A: Lines 2–3: approval requested and granted
    T->>A: Line 4: a second write succeeds
    A->>R: write_after_success
```

## 2. Read the Python from the outside in

- [`trace_lab/__main__.py`](../trace_lab/__main__.py) is the command-line entry point. It opens the file and chooses how to print the result. It does not decide whether an event is allowed.
- [`parse_event`](../trace_lab/audit.py) turns one JSON line into an `Event`: a small record containing a run ID, action ID, kind, and timestamp with a timezone.
- [`audit`](../trace_lab/audit.py) loops through the lines and keeps a dictionary. Think of a dictionary as labeled drawers: `(run_id, action_id)` is the label, and each drawer tracks whether approval was requested, granted, and whether a write succeeded.
- A `Finding` is just a record of where the rule broke. The reporting code can change how it displays findings without changing the rule.

One deliberate choice: process events in their file order, and flag a timestamp that goes backwards within a run. Sorting after the fact could place an approval ahead of a write that was earlier in the recorded sequence. The lab refuses to use reordered events as evidence of approval.

## 3. Understand the test-driven decision

The regression test for duplicate writes uses four events: request → approval → success → success. The assertion is specific: **line 4 must produce `write_after_success`**. If someone removes that check, the test fails even if the CLI still prints a report. The clean retry test covers the other side: failure before the first success must remain allowed.

This is the plan → test → implementation → review loop emphasized in Superpowers. The lab uses the method; it does not install the plugin or copy its code.

Review checklist: can an approval leak across runs? Are failures distinguished from successes? Are line numbers correct when the file includes blank or malformed rows? Does the code report a problem without pretending to repair the source system?

## 4. See the difference between instructions, a skill, and a hook

- **`CLAUDE.md`** is the project's context. It tells Claude the workflow and constraints before you pick a task.
- **`/trace-triage bad`** explicitly starts a reusable procedure. The skill limits the choice to a bundled fixture, runs the same CLI with your approval as needed, and summarizes actual findings.
- **The post-edit hook** is automatic once you explicitly trust the project's configuration in Claude Code. An `Edit` or `Write` event calls a Python script. The script checks that the file belongs to the lab, then runs the test suite. A failed test reaches Claude as feedback; the edit has already happened. The hook is not a sandbox.

You can verify the hook without Claude. In the repo directory:

```sh
printf '%s\n' '{"tool_input":{"file_path":"trace_lab/audit.py"}}' | python3 .claude/hooks/after_edit.py
```

To use Claude interactively, follow [Anthropic’s local setup guide](https://code.claude.com/docs/en/setup), open `claude` from the project directory, review its trust prompt, and enter `/trace-triage bad`. There is nothing to implement.

## 5. Separate testing from AI review in GitHub

Ordinary CI runs deterministic tests. The optional review job is manually triggered by a maintainer on `main`; it uses only read tools, runs without a persistent checkout credential, and does not open or comment on PRs. Keeping it away from PR and issue events avoids handing arbitrary public content to a credentialed job. With no key, it skips; enabling it requires an Anthropic API key stored as a GitHub Actions secret and can incur model charges. Do not paste a key into chat or commit it.

**Check your understanding:** Why does the approval on line 3 not clear line 1? Because line 1 is a historical observation. The policy uses what was known *before* the write, not what was approved after it.
