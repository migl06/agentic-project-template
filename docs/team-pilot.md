# Team protocol pilot (issue #11)

Two people, four agents, a few real tasks. Run it in a repository created from this template, with the **team** profile applied (`docs/github-settings.md`).

## Before

- [ ] Team profile applied; each agent runs with a token scoped to issues and pull requests, not a personal admin token.
- [ ] Each task is an Agent task issue with responsible person and agent, write area and dependencies filled in.
- [ ] A Project board with the statuses `Ready`, `In progress`, `Review`, `Done`, `Blocked` (see `CONTRIBUTING.md`).

## Log (one line per event)

| Date | Task | What happened | Counts against |
| --- | --- | --- | --- |
| | | Two people or agents started the same task | no double start |
| | | An agent used a permission it should not have | least privilege |
| | | An outsider could not tell what is blocked or who decides | visibility |
| | | An agent left its write area, or an interface contract was missing | #8, #9 |

## After

Pass if the log has no entry under the first three rows. Record the result and the changes it caused in `CHANGELOG.md`, and feed the log into #14 and #15.
