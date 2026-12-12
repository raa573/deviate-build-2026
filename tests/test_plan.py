"""Data checks that need no API keys. Run: uv run python -m pytest"""

from itertools import product

import pytest

from deviate.app import BUSINESSES, DATA, PLACES, build_plan


@pytest.mark.parametrize("business,place", product(BUSINESSES, PLACES))
def test_every_plan_is_complete(business, place):
    steps = build_plan({"business": business, "place": place})["steps"]
    phases = [s["phase"] for s in steps]
    assert steps[0]["id"] == "advisor" and steps[-1]["id"] == "open"
    assert "Get licensed" in phases
    assert phases == sorted(phases, key=list(dict.fromkeys(s["phase"] for s in DATA["steps"])).index)


def test_every_step_names_an_office_fee_and_source():
    ids = [s["id"] for s in DATA["steps"]]
    assert len(ids) == len(set(ids))
    for s in DATA["steps"]:
        assert s["office"]["name"] and s["fee"]["label"], s["id"]
        assert s["sources"] or s["id"] == "open", s["id"]
        assert (s["fee"]["min"] is None) == (s["fee"]["max"] is None), s["id"]
        assert all(h in DATA["providers"] for h in s["help"]), s["id"]


def fees(**answers):
    return {s["id"]: s["fee"]["max"] for s in build_plan(answers)["steps"]}


def test_answers_change_the_plan():
    small = fees(business="restaurant", place="chicago", size="s1", entity="llc")
    assert small["retail-chicago"] == 660 and small["structure"] == 150 and "dba" not in small
    sole = fees(business="restaurant", place="chicago", entity="sole")
    assert "structure" not in sole and "dba" in sole
    truck = fees(business="truck", place="chicago", cook="no", gas="no")
    assert truck["truck-chicago"] == 700 and "truck-fire-chicago" not in truck


def test_questions_and_variants_use_real_answers():
    options = {q["id"]: {o["id"] for o in q.get("options", [])} for q in DATA["questions"]}
    rules = [q["when"] for q in DATA["questions"] if "when" in q]
    rules += [v["when"] for s in DATA["steps"] for v in s["variants"]]
    for rule in rules:
        for key, allowed in rule.items():
            assert set(allowed) <= options[key], rule
    assert options["business"] == set(BUSINESSES) and options["place"] == set(PLACES)


def test_launch_path_research_is_in_the_plan():
    cafe = fees(business="restaurant", place="unincorporated")
    assert cafe["occupancy-county"] == 250 and {"legal", "bank", "insurance", "allergen"} <= set(cafe)
    assert "occupancy-county" not in fees(business="caterer", place="unincorporated", kitchen="shared")
    assert fees(business="cottage", place="unincorporated")["occupancy-county"] is None
    truck = build_plan({"business": "truck", "place": "chicago", "gas": "yes"})["steps"]
    assert "$350,000" in next(s["why"] for s in truck if s["id"] == "insurance")
