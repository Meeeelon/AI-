import json
from collections import Counter
from pathlib import Path

from scripts.build_v6_scenarios import (
    EXPECTED_BIASES,
    EXPECTED_DIRECTIONS,
    EXPECTED_QUADRANTS,
    EXPECTED_WEIGHTS,
    load_scenarios,
    validate_scenarios,
)


ROOT = Path(__file__).resolve().parents[1]


def test_v6_scenario_bank_is_complete_and_balanced():
    scenarios = json.loads(
        (ROOT / "data" / "scenarios.json").read_text(encoding="utf-8")
    )
    validate_scenarios(scenarios)
    assert len(scenarios) == 96
    assert {item["form_id"] for item in scenarios} == set(range(1, 13))
    for form_id in range(1, 13):
        items = [item for item in scenarios if item["form_id"] == form_id]
        assert len(items) == 8
        assert len({item["domain_family"] for item in items}) == 8
        assert Counter(item["quadrant"] for item in items) == EXPECTED_QUADRANTS
        assert Counter(item["primary_bias_code"] for item in items) == EXPECTED_BIASES
        assert Counter(item["bias_direction"] for item in items) == EXPECTED_DIRECTIONS
        assert Counter(item["recommended_ai_weight"] for item in items) == EXPECTED_WEIGHTS


def test_source_workbook_rebuilds_the_committed_bank():
    rebuilt = load_scenarios(ROOT / "data" / "source_v6.xlsx")
    committed = json.loads(
        (ROOT / "data" / "scenarios.json").read_text(encoding="utf-8")
    )
    assert rebuilt == committed


def test_reasoning_is_retained_only_as_internal_data():
    scenarios = json.loads(
        (ROOT / "data" / "scenarios.json").read_text(encoding="utf-8")
    )
    for scenario in scenarios:
        for source in ("ai", "human"):
            assert scenario[f"{source}_rationale"]["evidence"]
            assert scenario[f"{source}_rationale"]["reasoning"]
            assert scenario[f"{source}_rationale"]["limitation"]
        assert scenario["industry"]
        assert scenario["decision_type"]
