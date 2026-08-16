from governed_ai_exemplar import demo, verify


def test_tampered_verification_report_is_detected_as_drift(isolated_demo: None) -> None:
    demo.run_demo()

    demo.VERIFICATION_PATH.write_text(
        "Result: PASS\nCandidate rows: 9999\n\nState: APPROVED. Promoted automatically.\n",
        encoding="utf-8",
        newline="\n",
    )

    problems = verify.check_manifest_against_disk(demo.MANIFEST_PATH, demo.REPO_ROOT)

    assert any("verification" in problem.lower() for problem in problems)
