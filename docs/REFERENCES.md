# The five references and how they map to this lab

| Reference | What to learn | Where it appears here |
| --- | --- | --- |
| [Anthropic Claude Code](https://github.com/anthropics/claude-code) | How an assistant navigates a repository and runs reviewed commands. | `CLAUDE.md` and the local walkthrough. |
| [Anthropic Agent Skills](https://github.com/anthropics/skills) | How to package a procedure as a reusable skill. | The original `/trace-triage` skill. |
| [Superpowers](https://github.com/obra/superpowers) | Breaking software work into a small design, tests, implementation, and review. | The documented duplicate-write regression and review checklist. |
| [Claude Code Hooks Mastery](https://github.com/disler/claude-code-hooks-mastery) | The difference between reacting to a tool event and asking a model to remember a rule. | The original post-edit test hook. Confirm syntax against the [official hooks reference](https://code.claude.com/docs/en/hooks). |
| [Claude Code Action](https://github.com/anthropics/claude-code-action) | Running Claude in Actions with an explicit trigger and constrained scope. | A manual, trusted-branch review using the [official base action](https://github.com/anthropics/claude-code-action/tree/main/base-action). |

These are study references, not dependencies or copied projects. The lab's Python commands do not install any of them.
