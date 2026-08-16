# Security

This repository is public by intent and contains only synthetic, fabricated
data. It has no runtime network access and no API/AI dependency, and no
credentials of any kind. No network or external publication capability
exists anywhere in this codebase. The demo's gated `external_publish`
action (see `policies/authority.yaml`) is a deliberately local, reversible
publication simulation that writes a gitignored file under `published/`
when explicitly authorised on a scratch policy, used solely to demonstrate
that the authority gate controls a real side effect — it does not reach any
network destination or external service.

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
