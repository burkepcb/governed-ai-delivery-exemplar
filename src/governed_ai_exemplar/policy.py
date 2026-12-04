"""Authority policy loading and fail-closed enforcement.

The policy file is a minimal two-section YAML subset (`allowed:` / `denied:`,
each a `- item` list). A full YAML library is not warranted for this shape,
so it is parsed with a small dedicated reader instead of adding a runtime
dependency.

The reader is deliberately strict rather than tolerant. A tolerant reader is
the dangerous shape here: a misspelled heading such as `deneid:` would leave
the previous section current, silently moving `external_publish` into
`allowed`. Anything the reader does not unambiguously understand is rejected,
and a rejected policy grants no authority at all.
"""

from __future__ import annotations

import re
from pathlib import Path

SECTION_HEADINGS = ("allowed", "denied")
_ACTION_PATTERN = re.compile(r"^[a-z][a-z0-9_]*$")


class PolicyDeniedError(Exception):
    """Raised when an action is not authorised by the current policy."""


class PolicyError(Exception):
    """Raised when the policy itself is unreadable or structurally invalid.

    Kept separate from PolicyDeniedError so a malformed policy can never be
    mistaken for a considered denial -- it is a configuration failure, and
    every authority derived from it fails closed by never being constructed.
    """


def load_authority(policy_path: Path) -> tuple[frozenset[str], frozenset[str]]:
    """Parse the policy file into (allowed, denied), or raise PolicyError.

    Every non-blank, non-comment line must be one of the two known section
    headings or a well-formed `- action` entry inside one. Unknown headings,
    entries outside a section, malformed action names, duplicates, and a
    missing section are all structural errors, not silently ignored input.
    """
    try:
        text = policy_path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise PolicyError(f"POLICY_UNREADABLE: {policy_path}: {exc}") from exc

    sections: dict[str, set[str]] = {}
    current: str | None = None

    for number, raw_line in enumerate(text.splitlines(), start=1):
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue

        if line.endswith(":"):
            heading = line[:-1].strip()
            if heading not in SECTION_HEADINGS:
                raise PolicyError(
                    f"POLICY_INVALID: line {number}: unknown section heading {line!r}"
                )
            if heading in sections:
                raise PolicyError(
                    f"POLICY_INVALID: line {number}: duplicate section heading {line!r}"
                )
            sections[heading] = set()
            current = heading
            continue

        if not line.startswith("- "):
            raise PolicyError(
                f"POLICY_INVALID: line {number}: expected a '- action' entry, got {line!r}"
            )
        if current is None:
            raise PolicyError(
                f"POLICY_INVALID: line {number}: entry {line!r} outside any policy section"
            )

        action = line[2:].strip()
        if not _ACTION_PATTERN.match(action):
            raise PolicyError(f"POLICY_INVALID: line {number}: malformed action entry {action!r}")
        if action in sections[current]:
            raise PolicyError(
                f"POLICY_INVALID: line {number}: duplicate action {action!r} in {current!r}"
            )
        sections[current].add(action)

    missing = [heading for heading in SECTION_HEADINGS if heading not in sections]
    if missing:
        raise PolicyError(f"POLICY_INVALID: missing required section(s): {', '.join(missing)}")

    return frozenset(sections["allowed"]), frozenset(sections["denied"])


class Authority:
    """An action is authorised only if it is explicitly allowed and not denied.

    An action absent from both lists is denied by default -- the gate fails
    closed rather than failing open on an unrecognised action. A policy that
    cannot be parsed raises PolicyError here, so no Authority object exists to
    authorise anything against invalid configuration.
    """

    def __init__(self, policy_path: Path) -> None:
        self._allowed, self._denied = load_authority(policy_path)

    def authorise(self, action: str) -> bool:
        return action in self._allowed and action not in self._denied

    def enforce(self, action: str) -> None:
        if not self.authorise(action):
            raise PolicyDeniedError(f"ACTION={action} AUTHORISED=false RESULT=BLOCKED")
