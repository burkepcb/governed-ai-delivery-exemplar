from governed_ai_exemplar import demo, evidence, verify


def test_tampered_verification_report_is_detected_as_drift(isolated_demo: None) -> None:
    demo.run_demo()

    demo.VERIFICATION_PATH.write_text(
        "Result: PASS\nCandidate rows: 9999\n\nState: APPROVED. Promoted automatically.\n",
        encoding="utf-8",
        newline="\n",
    )

    problems = verify.check_manifest_against_disk(demo.MANIFEST_PATH, demo.REPO_ROOT)

    assert any("verification" in problem.lower() for problem in problems)


def test_report_reproduction_checks_exact_bytes(isolated_demo: None) -> None:
    demo.run_demo()
    original = demo.VERIFICATION_PATH.read_bytes()
    demo.VERIFICATION_PATH.write_bytes(original.replace(b"\n", b"\r\n"))
    manifest = evidence.load_manifest(demo.MANIFEST_PATH)
    manifest["verification"]["sha256"] = evidence.sha256_of(demo.VERIFICATION_PATH)
    evidence.write_manifest(manifest, demo.MANIFEST_PATH)

    assert verify.check_manifest_against_disk(demo.MANIFEST_PATH, demo.REPO_ROOT) == []
    assert verify.check_pipeline_reproducibility(
        demo.INPUT_PATH, demo.MANIFEST_PATH, demo.REPO_ROOT
    ) == ["verification: report content does not match derived evidence state"]
