from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

try:
    from scripts.build_v4_scenarios import (
        DEFAULT_JSON,
        DEFAULT_XLSX,
        build_scenarios as build_v4_scenarios,
        clean_text,
    )
    from scripts.generate_v5_rationales import (
        DEFAULT_OUTPUT as DEFAULT_RATIONALES,
        VISIBLE_FIELDS,
        validate_rationales,
    )
except ModuleNotFoundError:
    from build_v4_scenarios import (  # type: ignore[no-redef]
        DEFAULT_JSON,
        DEFAULT_XLSX,
        build_scenarios as build_v4_scenarios,
        clean_text,
    )
    from generate_v5_rationales import (  # type: ignore[no-redef]
        DEFAULT_OUTPUT as DEFAULT_RATIONALES,
        VISIBLE_FIELDS,
        validate_rationales,
    )


def load_rationales(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise FileNotFoundError(
            f"V5 rationale file not found: {path}. "
            "Run scripts/generate_v5_rationales.py first."
        )
    return json.loads(path.read_text(encoding="utf-8"))


def visible_rationale(rationale: dict[str, Any]) -> dict[str, str]:
    return {
        field: clean_text(rationale[field])
        for field in VISIBLE_FIELDS
    }


def build_scenarios(
    xlsx_path: Path,
    rationale_path: Path = DEFAULT_RATIONALES,
) -> list[dict[str, Any]]:
    scenarios = build_v4_scenarios(xlsx_path)
    rationales = load_rationales(rationale_path)
    validate_rationales(rationales, scenarios)

    for scenario in scenarios:
        pair = rationales[scenario["id"]]
        scenario["ai_rationale"] = visible_rationale(pair["ai"])
        scenario["human_rationale"] = visible_rationale(pair["human"])
        scenario["version"] = 5

    validate_scenarios(scenarios)
    return scenarios


def validate_scenarios(scenarios: list[dict[str, Any]]) -> None:
    if len(scenarios) != 88:
        raise ValueError(f"Expected 88 scenarios, found {len(scenarios)}.")

    for scenario in scenarios:
        scenario_id = scenario["id"]
        if scenario["version"] != 5:
            raise ValueError(f"{scenario_id} must use data version 5.")
        for source in ("ai", "human"):
            rationale = scenario[f"{source}_rationale"]
            if not isinstance(rationale, dict):
                raise ValueError(
                    f"{scenario_id} {source}_rationale must be an object."
                )
            if tuple(rationale) != VISIBLE_FIELDS:
                raise ValueError(
                    f"{scenario_id} {source}_rationale must contain "
                    "evidence, reasoning and limitation in order."
                )
            for field in VISIBLE_FIELDS:
                if not clean_text(rationale[field]):
                    raise ValueError(
                        f"{scenario_id} {source}_rationale.{field} is empty."
                    )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Build and validate the Trust Balance V5 scenario bank."
    )
    parser.add_argument("--xlsx", type=Path, default=DEFAULT_XLSX)
    parser.add_argument(
        "--rationales",
        type=Path,
        default=DEFAULT_RATIONALES,
    )
    parser.add_argument("--json", type=Path, default=DEFAULT_JSON)
    parser.add_argument(
        "--check",
        action="store_true",
        help="Validate without writing the JSON output.",
    )
    args = parser.parse_args()

    scenarios = build_scenarios(args.xlsx, args.rationales)
    if not args.check:
        args.json.write_text(
            json.dumps(scenarios, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
    print(
        f"Validated {len(scenarios)} V5 scenarios across "
        f"{len({item['form_id'] for item in scenarios})} forms."
    )


if __name__ == "__main__":
    main()
