# 0001. Do not build shared agent memory or path locks yet

- Status: proposed
- Date: 2026-12-12

## Context

Issue #15 asks whether to build shared agent memory (an MCP server with SQLite) or path locks for parallel writing agents.
Its own rule: build only with evidence from the intentic evaluation (#14) and the team protocol pilot (#11). Neither has run yet, so no gap is recorded.

What a desk review of public sources found (blogs and READMEs, no controlled study, no numbers on conflict rates or token savings):

- One worktree and branch per agent is the common baseline. Tools that map one issue to one worktree (intentic, Baton, Agent Orchestrator, Orca) do not need locks for this.
- Worktrees defer conflicts to merge time and do not isolate ports, test databases or `refs/stash`. Locks bring deadlock risk and are advised only once agents wait too often.
- Task claiming works with plain files or issue state; no memory server is needed for it. This template already claims work through the issue (one responsible person and agent, `In progress`, write area, stale claim after 24 hours; see `CONTRIBUTING.md`).
- Shared memory servers exist (for example `mcp-agent-memory`), but no source measures that they save tokens. "80 percent fewer search tokens" stays unverified.

## Decision

We do not build shared memory or path locks now. The write-area field, one writer per issue and the interface-owner rule are the coordination layer until evidence says otherwise.

Revisit when the pilot (#11) or the intentic evaluation (#14) records, with concrete examples:

- Memory: agents repeatedly re-explore the same facts that `AGENTS.md` and `ARCHITECTURE.md` do not cover.
- Locks: two agents changed the same path although the write area was set, more than once.

If memory is ever built: entries are untrusted input (prompt injection), each has an author, date and source, and stale or wrong entries are found by a scheduled check and removed by a reviewed pull request.

## Consequences

No new component, dependency or maintenance cost. Duplicate or colliding work is caught by the issue protocol and at review, not earlier.
This record stays `proposed` until #11 and #14 have results; then it is accepted, or superseded by a new record that cites the gaps. Issue #15 stays open until then.
