# intentic evaluation (issue #14)

Status: **desk review only**. The week-long run with two parallel agents has not happened. Everything under "Open" must be answered by that run; do not treat it as known.

## Desk review (source: the intentic README and repository, 2026-12-12)

| Question | Finding |
| --- | --- |
| What is it | Open-source workspace for Claude Code, Codex, Cursor and Gemini, one git worktree per agent, plan approval before code, diff review before landing, Docker sandbox. MIT, all parts in one repository. |
| Cost | Software is free. Agents use your own AI accounts, no token markup. A hosted sandbox is optional and paid. |
| Setup | Sign in at app.intentic.dev (Google or an emailed code), then run one `curl ... \| sh` command on the host. Docker is required; the installer offers to install it. A desktop app and Docker Compose are also listed. |
| Works without the vendor account | **Unclear.** The platform stores only sign-in and the sandbox address, never files or prompts. Opening the sandbox at its local address skips the relay. Whether the sandbox runs without any sign-in is not stated. |
| Fit with this template | Same ideas: one worktree per agent, review before landing. It does not set up a ruleset, CODEOWNERS or issue forms. It has no stated rule for who works on which issue. |

Pipe-to-shell install: per this template's rules, download and read the script before running it.

## Open (needs the run)

- Does it run without a vendor account (Docker Compose path)?
- Do its agents read `AGENTS.md`, and does its landing flow respect the ruleset (pull request, independent review, `ci-gate`)? Landing must not push to `main`.
- Setup effort in minutes, and what broke.
- Gaps with a concrete example each: duplicate work, conflicts, wasted tokens, repeated exploration.

## Gaps seen

None recorded yet. Add each as: date, what happened, issue or PR link.

## Verdict

Not decided. Options: use as is, add a thin layer outside intentic, or fork. No fork without a recorded reason. Provisional lean: use as is, with this template's issue protocol (#8, #9) as the thin layer.
