from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from openpyxl import load_workbook


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_XLSX = ROOT / "data" / "source_v6.xlsx"
DEFAULT_JSON = ROOT / "data" / "scenarios.json"
SHEET_NAME = "情景数据库(已标注)"

EXPECTED_BIASES = Counter(
    {
        "algorithm_aversion": 1,
        "expert_halo": 1,
        "individual_difference": 3,
        "algorithm_appreciation": 2,
        "automation_dependency": 1,
    }
)
EXPECTED_QUADRANTS = Counter({"Q1": 2, "Q2": 2, "Q3": 2, "Q4": 2})
EXPECTED_WEIGHTS = Counter({20: 2, 40: 2, 60: 2, 80: 2})
EXPECTED_DIRECTIONS = Counter({"undertrust_ai": 4, "overtrust_ai": 4})

# The added form was authored before the fixed-form constraints were applied.
# These changes only align measurement metadata; scenario copy and conclusions
# remain exactly as supplied in the workbook.
FORM_12_CORRECTIONS = {
    "S91": {
        "quadrant": "Q2",
        "recommended_ai_weight": 60,
    },
    "S92": {
        "recommended_ai_weight": 80,
        "primary_bias_code": "individual_difference",
        "primary_bias_name": "个体差异偏见",
    },
    "S95": {
        "primary_bias_code": "individual_difference",
        "primary_bias_name": "个体差异偏见",
    },
}


def clean(value: Any) -> str:
    return "" if value is None else str(value).strip()


def parse_secondary_biases(value: Any) -> list[str]:
    text = clean(value)
    if not text:
        return []
    return [item.strip() for item in text.replace("；", ",").split(",") if item.strip()]


def load_scenarios(path: Path) -> list[dict[str, Any]]:
    workbook = load_workbook(path, data_only=True)
    sheet = workbook[SHEET_NAME]
    headers = [clean(cell.value) for cell in sheet[1]]
    rows: list[dict[str, Any]] = []

    for values in sheet.iter_rows(min_row=2, values_only=True):
        raw = dict(zip(headers, values, strict=True))
        scenario_id = clean(raw["id"])
        if not scenario_id:
            continue
        scenario = {
            "id": scenario_id,
            "form_id": int(raw["form_id"]),
            "domain_family": clean(raw["domain_family"]),
            "quadrant": clean(raw["quadrant"]),
            "industry": clean(raw["industry"]),
            "decision_type": clean(raw["decision_type"]),
            "title": clean(raw["title"]),
            "description": clean(raw["description"]),
            "history": clean(raw["history"]),
            "ai_conclusion": clean(raw["ai_conclusion"]),
            "human_conclusion": clean(raw["human_conclusion"]),
            "ai_rationale": {
                "evidence": clean(raw["ai_rationale_evidence"]),
                "reasoning": clean(raw["ai_rationale_reasoning"]),
                "limitation": clean(raw["ai_rationale_limitation"]),
            },
            "human_rationale": {
                "evidence": clean(raw["human_rationale_evidence"]),
                "reasoning": clean(raw["human_rationale_reasoning"]),
                "limitation": clean(raw["human_rationale_limitation"]),
            },
            "ai_source_label": clean(raw["ai_source_label"]),
            "human_source_label": clean(raw["human_source_label"]),
            "internal_ai_advice": clean(raw["internal_ai_advice"]),
            "internal_human_advice": clean(raw["internal_human_advice"]),
            "internal_ground_truth": clean(raw["internal_ground_truth"]),
            "recommended_ai_weight": int(raw["recommended_ai_weight"]),
            "primary_bias_code": clean(raw["primary_bias_code"]),
            "primary_bias_name": clean(raw["primary_bias_name"]),
            "secondary_bias_codes": parse_secondary_biases(
                raw["secondary_bias_codes"]
            ),
            "bias_direction": clean(raw["bias_direction"]),
            "bias_explanation": clean(raw["bias_explanation"]),
            "version": 6,
            "active": int(raw["active"]),
        }
        scenario.update(FORM_12_CORRECTIONS.get(scenario_id, {}))
        rows.append(scenario)

    validate_scenarios(rows)
    return rows


def validate_scenarios(scenarios: list[dict[str, Any]]) -> None:
    if len(scenarios) != 96:
        raise ValueError(f"Expected 96 scenarios, found {len(scenarios)}.")
    if len({item["id"] for item in scenarios}) != 96:
        raise ValueError("Scenario IDs must be unique.")

    forms: dict[int, list[dict[str, Any]]] = defaultdict(list)
    for scenario in scenarios:
        forms[int(scenario["form_id"])].append(scenario)
        scenario_id = scenario["id"]
        required = (
            "domain_family",
            "industry",
            "decision_type",
            "title",
            "description",
            "history",
            "ai_conclusion",
            "human_conclusion",
            "ai_source_label",
            "human_source_label",
            "bias_explanation",
        )
        for field in required:
            if not clean(scenario[field]):
                raise ValueError(f"{scenario_id}.{field} is required.")
        if scenario["ai_conclusion"] == scenario["human_conclusion"]:
            raise ValueError(f"{scenario_id} conclusions must differ.")
        if scenario["version"] != 6:
            raise ValueError(f"{scenario_id} must use version 6.")
        for source in ("ai", "human"):
            rationale = scenario[f"{source}_rationale"]
            for field in ("evidence", "reasoning", "limitation"):
                if not clean(rationale.get(field)):
                    raise ValueError(
                        f"{scenario_id}.{source}_rationale.{field} is required."
                    )

    if set(forms) != set(range(1, 13)):
        raise ValueError("Forms must be numbered from 1 to 12.")
    for form_id, items in sorted(forms.items()):
        if len(items) != 8:
            raise ValueError(f"Form {form_id} must contain 8 scenarios.")
        if len({item["domain_family"] for item in items}) != 8:
            raise ValueError(f"Form {form_id} contains duplicate domains.")
        checks = {
            "quadrants": (
                Counter(item["quadrant"] for item in items),
                EXPECTED_QUADRANTS,
            ),
            "biases": (
                Counter(item["primary_bias_code"] for item in items),
                EXPECTED_BIASES,
            ),
            "directions": (
                Counter(item["bias_direction"] for item in items),
                EXPECTED_DIRECTIONS,
            ),
            "weights": (
                Counter(item["recommended_ai_weight"] for item in items),
                EXPECTED_WEIGHTS,
            ),
        }
        for label, (actual, expected) in checks.items():
            if actual != expected:
                raise ValueError(
                    f"Form {form_id} has invalid {label}: {dict(actual)}."
                )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Build and validate the Trust Balance V6 scenario bank."
    )
    parser.add_argument("--xlsx", type=Path, default=DEFAULT_XLSX)
    parser.add_argument("--json", type=Path, default=DEFAULT_JSON)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    scenarios = load_scenarios(args.xlsx)
    if not args.check:
        args.json.write_text(
            json.dumps(scenarios, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
    print("Validated 96 V6 scenarios across 12 balanced forms.")


if __name__ == "__main__":
    main()
