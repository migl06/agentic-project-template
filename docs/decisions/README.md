# Decision records

One short file per architecture-level decision, so the reason stays reviewable next to the change.

## When to write one

Add a record in the **same pull request** when the change:

- alters the architecture (a component, a boundary, how components talk to each other), which means `ARCHITECTURE.md` changes,
- adds a dependency, or
- changes an API or a schema.

Do not write records for ordinary changes. A record is for a choice that someone will later ask "why?" about.
CI fails a pull request that changes `ARCHITECTURE.md` without adding or changing a record.

## How

1. Copy [0000-template.md](0000-template.md) to `NNNN-short-title.md`, with the next free four-digit number.
2. Fill in context, decision and consequences. Keep it to one page.
3. Link it from the pull request and, where it applies, from `ARCHITECTURE.md`.

An accepted record is not edited to change the decision. Write a new record and set the old one to `superseded by NNNN`.
