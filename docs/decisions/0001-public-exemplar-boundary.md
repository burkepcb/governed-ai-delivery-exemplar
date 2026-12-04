# 0001 - Public exemplar boundary

## Context

This repository demonstrates a governed AI delivery pattern (Intent →
Bounded Work → Implementation → Authority Gate → Verification → Evidence →
Human Decision) publicly. Private workflow design informed the exemplar.
That private work contains business logic and other content that cannot be
shared.

## Decision

Build a standalone repository containing only:

- Synthetic, fabricated input data (no real people, students, employers,
  clients, or other private subjects).
- A thin vertical slice — exactly one workflow (messy CSV → validated,
  normalised, deduplicated, verified, evidenced candidate output), not a
  general framework.
- A generic reimplementation of the delivery pattern's shell and gate
  mechanics, not a copy of any private repository's actual source, tests,
  or domain logic.
- No production business logic, private datasets, or production agent
  orchestration.

The repository has its own root commit and does not carry over git history
or domain implementation from any private repository.

The repository is for technical evaluation. The [copyright
notice](../../COPYRIGHT.md) reserves all rights. Any change to reuse terms
is a separate decision.

## Alternatives considered

- **Publish a redacted copy of a private repository.** Rejected: redaction
  is error-prone and the result would still be shaped by private domain
  decisions, not a clean generic demonstration.
- **Publish only documentation, no working code.** Rejected: the pattern's
  value is that the gate and verification are real and runnable, not just
  described.

## Consequences

- The exemplar is deliberately small. It shows the pattern on one
  synthetic workflow, not the private work that informed it.
- Anyone extending this repository publicly must keep new content
  synthetic and generic, or open a new decision record explaining why an
  exception is warranted.

## Date

2026-08-16

Amended 2026-12-04: the context now says that private workflow design
informed the exemplar, replacing the earlier claim about where the pattern
was proven.

## Reviewer

Paul Burke
