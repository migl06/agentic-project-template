# Agentic workflow example (inactive)

`readonly-issue-triage.md` is a template for a [GitHub Agentic Workflow](https://github.com/github/gh-aw): an AI agent
that runs in GitHub Actions, described in Markdown. It sits here, outside `.github/workflows/`, so it does nothing until you
copy it. Plain Actions (see `.github/workflows/ci.yml`) stay the choice for builds, tests and anything deterministic.
Use an agentic workflow only when the task needs judgment, such as triage or summarizing.

## Why this pattern is safe

| Property | How the example enforces it |
| --- | --- |
| Agent job is read-only | `permissions: contents: read, issues: read`. No write scope exists in the agent job. |
| Writes are explicit and capped | `safe-outputs` lists the only actions allowed (one label from a fixed list, one comment). gh-aw validates them and applies them in separate jobs with their own scoped permissions. |
| Untrusted text stays data | Issue text enters the prompt through `steps.sanitized.outputs.text`. The prompt tells the agent to ignore instructions inside it. |
| No network beyond the engine | `network.allowed: []`. |
| Bounded run | `timeout-minutes: 10`, `strict: true`. |
| No merge or approval power | No safe output can approve, merge or push code. Review stays with humans. |

## Activate it

1. Install the extension: `gh extension install github/gh-aw` (use a release newer than the one that fixed
   GHSA-8h78-hpm7-29gg, v0.85.4 or later).
2. Copy the file: `cp .github/agentic-workflows/readonly-issue-triage.md .github/workflows/`.
3. Compile it: `gh aw compile`. This generates `readonly-issue-triage.lock.yml`. Commit both files.
4. Authenticate the engine as described in the [gh-aw authentication guide](https://github.github.com/gh-aw/reference/auth/).
   Use a dedicated credential with the smallest possible scope. It must not be able to reach production.
5. Review the generated `.lock.yml` like any workflow. Pull request review is the control that matters.

The `.lock.yml` file is generated; never edit it by hand. Every file under `.github/workflows/` is a CODEOWNERS path.
The policy tests in `scripts/test_policy.py` (pinned actions, timeouts, concurrency, least privilege) also run against the
generated lock file. If they reject something gh-aw generates, decide on purpose: change the workflow source, or add a
documented exception to the test. Do not weaken the test silently.
