from pathlib import Path


def test_project_documentation_exists():
    root = Path(__file__).resolve().parents[1]
    required = [
        root / "README.md",
        root / "docs" / "CONTINUITY.md",
        root / "docs" / "PROJECT_SPEC.md",
        root / "docs" / "LEGAL_MATRIX.md",
        root / "docs" / "ARCHITECTURE.md",
        root / "docs" / "DEVELOPMENT_LOG.md",
        root / "docs" / "NEXT_STEPS.md",
        root / "docs" / "DATA_MODEL.md",
    ]
    missing = [str(path.relative_to(root)) for path in required if not path.is_file()]
    assert not missing, f"Documentation files missing: {missing}"
