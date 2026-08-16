# 0001 - Public exemplar boundary

## Context

This repository demonstrates a governed AI delivery pattern (Intent →
Bounded Work → Implementation → Authority Gate → Verification → Evidence →
Human Decision) publicly. The pattern itself was proven on private, domain-specific
production systems that contain production business logic and other content
that cannot be shared.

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

No open-source licence is granted. `COPYRIGHT.md` asserts all rights
reserved. This is a deliberate V1 choice, not an oversight: the repository's
purpose at this stage is show-and-tell for technical evaluation, not
third-party reuse. This can be revisited as a separate decision before
publication.

## Alternatives considered

- **Publish a redacted copy of a private repository.** Rejected: redaction
  is error-prone and the result would still be shaped by private domain
  decisions, not a clean generic demonstration.
- **Publish only documentation, no working code.** Rejected: the pattern's
  value is that the gate and verification are real and runnable, not just
  described.

## Consequences

- The exemplar is deliberately small and cannot demonstrate every
  capability of the private systems it is inspired by.
- Anyone extending this repository publicly must keep new content
  synthetic and generic, or open a new decision record explaining why an
  exception is warranted.

## Date

2026-08-16

## Reviewer

Paul Burke
