# Security

The demo uses synthetic data and runs locally without network services or
credentials. A scratch policy can allow the `external_publish` simulation
to write an ignored file under `published/`. The supplied policy blocks
that write.

## Trusted local checkout

The demo and verifier assume a trusted local checkout whose files stay
in place during the run. Before writing evidence, the demo checks that each
destination is the path set by the implementation, with no symlink or
junction redirect. Existing parents must be directories and an existing
target must be a regular file. The command also checks the publication
destination at this point if policy permits the simulation. A failed
initial check stops the command before any evidence or publication write.

The authority policy applies to the actions the demo declares and checks.
All other access is governed by the operating environment.

## Reporting a suspected leak

If you believe a credential, token, or real (non-synthetic) data has been
committed to this repository:

1. Do not open a public issue describing it.
2. If this repository is hosted on GitHub and GitHub Private Vulnerability
   Reporting is enabled for it (Security tab → "Report a vulnerability"),
   use that mechanism. If it is not available, hold the report rather than
   disclosing details publicly, until a private channel exists.
3. Treat anything committed as compromised. Revoke/rotate first; removal
   from history follows as a separate, deliberate step, not a unilateral
   force-push.
