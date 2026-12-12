"""Food Scout's checked fees. Needs no API keys. Run: uv run python -m pytest"""

import sys
from itertools import product
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "main-street-scout"))
import scout  # noqa: E402


def facts(kind, where, area):
    return "\n".join(r["content"] for r in scout.checked_facts(kind, where, area))


@pytest.mark.parametrize(
    "kind,where,area",
    [(k, *p) for k, p in product(scout.FOOD_TYPES, [(scout.CHICAGO, "Pilsen"), (scout.SUBURB, "Evanston"), (scout.SUBURB, "Cicero")])],
)
def test_every_food_type_gets_checked_facts(kind, where, area):
    results = scout.checked_facts(kind, where, area)
    assert results and all(r["url"].startswith("https://") and "CHECKED BY DEVIATE" in r["content"] for r in results)


def test_chicago_certificate_fee_is_the_official_one():
    assert "$52 city certificate" in facts("Food truck", scout.CHICAGO, "Pilsen")


def test_towns_with_their_own_health_department_get_their_own_office():
    assert "Evanston Health Department" in facts("Bakery", scout.SUBURB, "Evanston")
    assert "Evanston Health Department" not in facts("Bakery", scout.SUBURB, "Cicero")


def test_checked_facts_come_first_and_keep_the_page_text(monkeypatch):
    checked = scout.checked_facts("Food truck", scout.CHICAGO, "Pilsen")
    blog = {"title": "Blog", "url": "https://blog.example", "content": "The certificate costs $45"}
    monkeypatch.setattr(scout, "gather", lambda queries: [{**checked[0], "content": "Renews every two years"}, blog])
    monkeypatch.setattr(scout, "ask_claude", lambda prompt, **kw: prompt)
    sources = scout.build_section({"title": "t", "instruction": "i", "queries": [], "checked": checked})["sources"]
    assert [s["url"] for s in sources] == [c["url"] for c in checked] + [blog["url"]]
    assert sources[0]["content"].startswith("CHECKED BY DEVIATE") and "Renews every two years" in sources[0]["content"]
