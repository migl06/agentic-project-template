# Setup

You created a repository from this template. An agent walks you through the setup; do not edit the placeholder files by hand first.
Already have a project? Do not use this page: the template cannot be applied to an existing repository, so follow
["Already have a project?"](README.md#already-have-a-project) in the README and run the `project-adopt` skill instead.

## 1. Start the guided setup

Open the repository root in your coding agent and run the `project-bootstrap` skill.

| Agent | How |
| --- | --- |
| Claude Code | `/project-bootstrap` |
| GitHub Copilot (CLI, VS Code, cloud agent) | "Run the project-bootstrap skill." |
| Codex, Gemini CLI, Cursor, others | "Read `.agents/skills/project-bootstrap/SKILL.md` and follow it." |

The skill lives in `.agents/skills/project-bootstrap/SKILL.md` (canonical), `.github/skills/project-bootstrap/SKILL.md` and
`.claude/skills/project-bootstrap/SKILL.md`. The copies are identical; `make sync-skills` re-creates them.

## 2. What the skill does

1. **Freshness check.** Reads `.template-meta.json`. If the last template review is older than 90 days, it warns you and, with your approval,
   researches changes in GitHub agent features, the AGENTS.md standard, GitHub Actions and the bundled frameworks, proposes updates,
   and records the new review date in the template repository (as a pull request or an issue).
2. **Interview.** Project goal, audience, tech stack, architecture constraints, quality goals.
3. **File generation.** `README.md`, `ARCHITECTURE.md`, `AGENTS.md`, `Makefile`, CI workflows, Dependabot config and the agent sandbox.
4. **Framework.** You choose Spec Kit (default), OpenSpec or BMAD-METHOD; the skill runs the current CLI to initialize it.
5. **Clean-up.** Removes template-only files and commits locally. Nothing is pushed without your approval.

## 3. Afterwards

- Review the commits, then push.
- Apply the GitHub settings: `scripts/apply-github-settings.sh --dry-run`, then without `--dry-run`. Work through [docs/github-settings.md](docs/github-settings.md) for what cannot be automated.

## Keep the template current

For the maintainer of the template repository itself.

- `.template-meta.json` records when the template was last reviewed (`last_checked`) and which upstream versions were reviewed.
- A scheduled workflow (`quarterly-template-check.yml`) compares them every three months and opens one `template-update` issue if a minor or major release appeared.
- After reviewing, open a pull request that updates `last_checked` and the `reviewed_*` values. Projects created from the template then see the new date.
