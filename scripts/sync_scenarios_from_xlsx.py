from __future__ import annotations

import argparse
import json
from pathlib import Path

from openpyxl import load_workbook


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_XLSX = ROOT / "data" / "source_demo资料库.xlsx"
DEFAULT_JSON = ROOT / "data" / "scenarios.json"


FIELD_MAP = {
    "情境标题": "title",
    "任务场景": "description",
    "AI 的建议": "ai_advice",
    "人类专家的建议": "human_advice",
    "历史经验": "history",
}


def normalized_quadrant(value: str) -> str:
    return value.split(":", 1)[0].strip()


def normalized_ground_truth(value: str) -> str:
    if value.strip().startswith("AI"):
        return "ai"
    if value.strip().startswith("人类"):
        return "human"
    raise ValueError(f"Unsupported ground truth: {value}")


def sync(xlsx_path: Path, json_path: Path) -> int:
    existing = json.loads(json_path.read_text(encoding="utf-8"))
    by_id = {item["id"]: item for item in existing}

    workbook = load_workbook(xlsx_path, data_only=True)
    sheet = workbook["资料库"]
    headers = {
        str(cell.value).strip(): index
        for index, cell in enumerate(sheet[1])
        if cell.value
    }

    updated = 0
    for values in sheet.iter_rows(min_row=2, values_only=True):
        scenario_id = str(values[headers["ID"]]).strip()
        if scenario_id not in by_id:
            raise KeyError(
                f"{scenario_id} is missing from {json_path.name}. "
                "Add backend-only scoring fields before syncing."
            )
        scenario = by_id[scenario_id]
        scenario["quadrant"] = normalized_quadrant(
            str(values[headers["象限"]])
        )
        for excel_name, json_name in FIELD_MAP.items():
            scenario[json_name] = str(values[headers[excel_name]]).strip()
        scenario["ground_truth"] = normalized_ground_truth(
            str(values[headers["情景结果"]])
        )
        updated += 1

    ordered = sorted(by_id.values(), key=lambda item: item["id"])
    json_path.write_text(
        json.dumps(ordered, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return updated


def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "Sync editable scenario text from the source Excel workbook "
            "while preserving backend scoring fields."
        )
    )
    parser.add_argument(
        "--xlsx",
        type=Path,
        default=DEFAULT_XLSX,
    )
    parser.add_argument(
        "--json",
        type=Path,
        default=DEFAULT_JSON,
    )
    args = parser.parse_args()
    count = sync(args.xlsx, args.json)
    print(f"Updated {count} scenarios.")


if __name__ == "__main__":
    main()
