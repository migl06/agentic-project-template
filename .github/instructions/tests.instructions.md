---
applyTo: "**/test_*.py,**/*_test.*,**/*.test.*,**/*.spec.*,**/tests/**"
---

<!-- Example of a path-specific rule file. Keep the glob in `applyTo` narrow and adapt it to the stack during bootstrap. -->

# Test files

- One behavior per test. Name it after the behavior (`rejects_empty_password`), not the function.
- Arrange, act, assert. No loops or conditionals in tests.
- Make tests deterministic: no network, no wall-clock time, no unseeded randomness, no shared state between tests.
- Mock only at system boundaries (HTTP, database, clock). Never mock the unit under test.
- A bug fix starts with a failing test that reproduces the bug.
