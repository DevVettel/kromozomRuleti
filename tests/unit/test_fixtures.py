"""Frontend'in kullandığı örnek JSON'lar motorun gerçek çıktısıyla aynı kalmalı."""

import json
from pathlib import Path

import pytest

from fixtures.build import build_fixtures

FIXTURES = Path(__file__).parent.parent / "fixtures"
EXPECTED = build_fixtures()


@pytest.mark.parametrize("name", sorted(EXPECTED))
def test_fixture_is_up_to_date(name: str) -> None:
    path = FIXTURES / name
    assert path.exists(), f"{name} yok: python tests/fixtures/build.py"
    on_disk = json.loads(path.read_text(encoding="utf-8"))
    assert _same(on_disk, EXPECTED[name]), f"{name} eskimiş: python tests/fixtures/build.py"


def test_no_stale_fixture_files() -> None:
    on_disk = {path.name for path in FIXTURES.glob("*.json")}
    assert on_disk == set(EXPECTED)


def _same(left: object, right: object) -> bool:
    """JSON ağaçlarını karşılaştırır; ondalıklarda yalnızca yuvarlama farkına izin verir."""
    if isinstance(left, float) or isinstance(right, float):
        return left == pytest.approx(right, abs=1e-9)
    if isinstance(left, dict) and isinstance(right, dict):
        return left.keys() == right.keys() and all(_same(left[k], right[k]) for k in left)
    if isinstance(left, list) and isinstance(right, list):
        return len(left) == len(right) and all(
            _same(a, b) for a, b in zip(left, right, strict=True)
        )
    return left == right
