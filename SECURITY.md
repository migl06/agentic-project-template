# Security policy

## Supported versions

Only the latest release and the current `main` branch receive security fixes.

## Reporting a vulnerability

Do not open a public issue. Use private vulnerability reporting: open the **Security** tab of this repository and choose
**Report a vulnerability**. Please include the affected version or commit, steps to reproduce, the impact, and a suggested fix if you have one.

You will get an acknowledgment within 7 days and a status update at least every 14 days until the report is resolved.
Fixes are published with a GitHub security advisory, and reporters are credited unless they prefer to stay anonymous.

## Scope

In scope: the code, workflows and configuration of this repository.
Out of scope: vulnerabilities in third-party dependencies (report them upstream; Dependabot tracks them here), social engineering, and denial of service by volume.

## How this repository protects itself

- Secret scanning with push protection, Dependabot alerts and security updates, and CodeQL.
- Workflows use least-privilege tokens, pin actions to commit SHAs, and never use `pull_request_target`.
- `main` accepts changes through pull requests only, with required checks and code owner review for critical paths.
- AI agents work through pull requests and cannot approve or merge.
