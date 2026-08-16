"""Regression tests for structurally valid Python provenance.

`tool.python` stays descriptive provenance -- it is deliberately not pinned
to the interpreter performing verification -- but it must still be a version
string rather than arbitrary data."""

from __future__ import annotations

import platform

import pytest

from governed_ai_exemplar import demo, evidence, verify


def _set_tool_python(value: object) -> None:
    manifest = evidence.load_manifest(demo.MANIFEST_PATH)
    manifest["tool"]["python"] = value
    evidence.write_manifest(manifest, demo.MANIFEST_PATH)


@pytest.mark.parametrize(
    "value",
    [
        ["3.11.9"],
        {"version": "3.11.9"},
        311,
        3.11,
        None,
        True,
        "",
        "   ",
        "python three point eleven",
        "latest",
        "3.11",
        "v3.11.9",
        "3.11.9; rm -rf /",
    ],
    ids=repr,
)
def test_structurally_invalid_tool_python_is_rejected(isolated_demo: None, value: object) -> None:
    demo.run_demo()
    _set_tool_python(value)

    problems = verify.check_tool_provenance(demo.MANIFEST_PATH)

    assert any(problem.startswith("tool.python:") for problem in problems)


@pytest.mark.parametrize("value", ["3.9.1", "3.11.9", "3.12.10", "3.13.0rc1", "4.0.0"])
def test_valid_version_string_is_accepted_even_when_it_is_not_the_running_runtime(
    isolated_demo: None, value: str
) -> None:
    """The recorded version is provenance about the run that produced the
    evidence, so verification must not require it to equal the interpreter
    verifying it now -- otherwise a CI patch-version bump would fail an
    otherwise sound pack."""
    demo.run_demo()
    _set_tool_python(value)

    problems = verify.check_tool_provenance(demo.MANIFEST_PATH)

    assert problems == []


def test_recorded_python_need_not_match_the_verifying_interpreter(isolated_demo: None) -> None:
    demo.run_demo()
    other_version = "3.9.1" if platform.python_version() != "3.9.1" else "3.10.1"
    _set_tool_python(other_version)

    assert other_version != platform.python_version()
    assert verify.check_tool_provenance(demo.MANIFEST_PATH) == []


def test_tool_name_and_version_remain_implementation_derived(isolated_demo: None) -> None:
    demo.run_demo()

    manifest = evidence.load_manifest(demo.MANIFEST_PATH)
    manifest["tool"]["name"] = "some_other_tool"
    manifest["tool"]["version"] = "9.9.9"
    evidence.write_manifest(manifest, demo.MANIFEST_PATH)

    problems = verify.check_tool_provenance(demo.MANIFEST_PATH)

    assert any(problem.startswith("tool.name:") for problem in problems)
    assert any(problem.startswith("tool.version:") for problem in problems)


def test_committed_evidence_records_a_valid_python_version() -> None:
    manifest = evidence.load_manifest(verify.MANIFEST_PATH)

    assert verify.PYTHON_VERSION_PATTERN.match(manifest["tool"]["python"])
    assert verify.check_tool_provenance(verify.MANIFEST_PATH) == []
