# Workflow audit

Check every file in `.github/workflows/` against this list. Report findings; change nothing without approval, one commit per workflow.
Do not rewrite a working pipeline to match the template. Fix the gaps.

| # | Check | Why | Typical fix |
| --- | --- | --- | --- |
| 1 | Top-level `permissions:` is set, as small as possible (`contents: read`); jobs that need more widen it per job | A default token can write to the repository | Add `permissions: contents: read`, widen per job |
| 2 | Every `uses:` is pinned to a full 40-character commit SHA with a version comment | Tags can be moved; a compromised tag runs in your pipeline | Resolve with `gh api repos/<owner>/<repo>/git/ref/tags/<tag>`; dereference annotated tags |
| 3 | Every job has `timeout-minutes` | A hung job burns minutes for six hours | Add a limit with margin |
| 4 | A `concurrency:` group exists; `cancel-in-progress` only for pull requests | Stale runs waste minutes and can race | `group: ci-${{ github.event.pull_request.number \|\| github.ref }}` |
| 5 | No `pull_request_target` that checks out or runs pull request code, and none that exposes secrets | A fork can run code with your secrets | Use `pull_request`; split privileged steps into a separate `workflow_run` job |
| 6 | No secrets in jobs that run agents or untrusted code; no `secrets: inherit` | A prompt injection can leak them | Pass only the named secret a job needs |
| 7 | `actions/checkout` has `persist-credentials: false` where later steps do not need to push | The token stays on disk for later steps | Add it |
| 8 | `${{ github.event.* }}` is never interpolated into `run:` | Script injection through titles and branch names | Pass the value through `env:` and quote it |
| 9 | The workflow runs on `merge_group` if a merge queue may be used | Required checks never report in a queue otherwise | Add `merge_group:` |
| 10 | One aggregate job reports the overall result | The ruleset can require a single stable check name | See below |

Aggregate job (`ci-gate`): add it to the workflow whose jobs must pass, listing those jobs in `needs`:

```yaml
  ci-gate:
    needs: [<existing-job-1>, <existing-job-2>]
    if: ${{ always() }}
    runs-on: ubuntu-24.04
    timeout-minutes: 5
    permissions: {}
    steps:
      - name: Fail unless every required job succeeded
        env:
          RESULTS: ${{ join(needs.*.result, ' ') }}
        run: |
          for result in $RESULTS; do
            if [ "$result" != "success" ]; then
              echo "::error::A required job finished with '$result'."
              exit 1
            fi
          done
```

If the project's CI has several workflows, put the gate in the one that runs on every pull request, or use the real check name of
the main job as the `context` in `scripts/ruleset-main.json` and `scripts/ruleset-main-team.json`. A required check that never reports blocks every merge.
