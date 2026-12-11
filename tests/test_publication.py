"""Small regression checks for publication summary validation."""

import json
from pathlib import Path

import pytest

from scripts.verify_publication import verify

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def test_published_summary_has_expected_cells() -> None:
    rows = json.loads((PROJECT_ROOT / "docs/data/phase4-summary.json").read_text())
    assert len(rows) == 8
    assert {row["runtime"] for row in rows} == {"baseline", "durable"}
    assert all(row["trials"] == 25 for row in rows)


def test_verifier_rejects_incomplete_dataset() -> None:
    with pytest.raises(ValueError, match="Expected 200 trials"):
        verify([], [])
