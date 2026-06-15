from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from pathlib import Path
from typing import Any

from openpyxl import load_workbook


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_XLSX = ROOT / "data" / "source_demo资料库_v2.xlsx"
DEFAULT_JSON = ROOT / "data" / "scenarios.json"

BIAS_BY_POSITION = (
    ("algorithm_aversion", "算法厌恶", "undertrust_ai"),
    ("expert_halo", "专家光环", "undertrust_ai"),
    ("individual_difference", "个体差异偏见", "undertrust_ai"),
    ("individual_difference", "个体差异偏见", "undertrust_ai"),
    ("algorithm_appreciation", "算法欣赏", "overtrust_ai"),
    ("automation_dependency", "自动化依赖", "overtrust_ai"),
    ("algorithm_appreciation", "算法欣赏", "overtrust_ai"),
    ("individual_difference", "个体差异偏见", "overtrust_ai"),
)

EXPECTED_BIAS_DISTRIBUTION = {
    "algorithm_aversion": 1,
    "expert_halo": 1,
    "individual_difference": 3,
    "algorithm_appreciation": 2,
    "automation_dependency": 1,
}

WEIGHT_BY_QUADRANT = {
    "Q1": 80,
    "Q2": 60,
    "Q3": 40,
    "Q4": 20,
}

SECONDARY_CODE_MAP = {
    "算法厌恶": "algorithm_aversion",
    "专家光环": "expert_halo",
    "独特性忽视": "uniqueness_neglect",
    "个性化偏差": "personalization_bias",
    "独特性寻求": "uniqueness_seeking",
    "算法欣赏": "algorithm_appreciation",
    "自动化偏见": "automation_bias",
    "客观主义谬误": "objectivism_fallacy",
    "道德责任转嫁": "moral_responsibility_transfer",
}

SOURCE_CUES = (
    "AI",
    "ai",
    "算法",
    "模型",
    "机器人",
    "大数据",
    "数据",
    "专家",
    "教授",
    "医生",
    "主管",
    "经理",
    "顾问",
    "老师",
    "资深",
    "根据",
    "分析",
)


def clean_text(value: Any) -> str:
    return re.sub(r"\s+", " ", str(value or "")).strip()


def normalize_quadrant(value: Any) -> str:
    quadrant = clean_text(value).split(":", 1)[0].strip()
    if quadrant not in WEIGHT_BY_QUADRANT:
        raise ValueError(f"Unsupported quadrant: {value}")
    return quadrant


def normalize_ground_truth(value: Any) -> str:
    text = clean_text(value)
    if text.startswith("AI"):
        return "ai"
    if text.startswith("人类"):
        return "human"
    raise ValueError(f"Unsupported ground truth: {value}")


def source_free_option(advice: str) -> str:
    text = clean_text(advice)
    if "：" in text:
        text = text.split("：", 1)[1].strip()

    marker_matches = list(
        re.finditer(r"(强烈建议|不建议|建议|推荐|判定|预测)", text)
    )
    if marker_matches:
        marker = marker_matches[-1]
        text = text[marker.start():]
    else:
        clauses = [
            clause.strip()
            for clause in re.split(r"[，；。]", text)
            if clause.strip()
        ]
        text = clauses[-1] if clauses else text

    text = re.sub(r"^(强烈建议)", "建议", text)
    text = re.sub(r"(模型|数据显示|分析显示|实验显示|评分显示)", "", text)
    text = re.sub(r"\s+", " ", text).strip(" ，。；")
    if len(text) > 70:
        text = text[:68].rstrip("，。；") + "…"
    return text


def scrub_source_cues(text: str) -> str:
    scrubbed = text
    replacements = {
        "AI": "",
        "ai": "",
        "算法": "",
        "模型": "",
        "机器人": "",
        "大数据": "历史资料",
        "数据": "资料",
        "资深": "",
        "专家": "",
        "教授": "",
        "医生": "",
        "主管": "",
        "经理": "",
        "顾问": "",
        "老师": "",
        "根据": "",
        "分析": "",
    }
    for source, replacement in replacements.items():
        scrubbed = scrubbed.replace(source, replacement)
    scrubbed = re.sub(r"\s+", " ", scrubbed).strip(" ，。；")
    return scrubbed


def secondary_bias_codes(raw_bias: str, primary_code: str) -> list[str]:
    prefix = re.split(r"[：:]", raw_bias, maxsplit=1)[0]
    labels = [item.strip() for item in prefix.split("/") if item.strip()]
    codes = [
        SECONDARY_CODE_MAP[label]
        for label in labels
        if label in SECONDARY_CODE_MAP
    ]
    return sorted({code for code in codes if code != primary_code})


def build_scenarios(xlsx_path: Path) -> list[dict[str, Any]]:
    workbook = load_workbook(xlsx_path, read_only=True, data_only=True)
    sheet = workbook.worksheets[0]
    headers = {
        clean_text(cell.value): index
        for index, cell in enumerate(sheet[1])
        if cell.value is not None
    }
    required = {
        "组号",
        "ID",
        "象限",
        "情境标题",
        "任务场景",
        "AI 的建议",
        "人类专家的建议",
        "历史经验",
        "情景结果",
        "心理学偏误触发点",
    }
    missing = required - headers.keys()
    if missing:
        raise ValueError(f"Missing workbook columns: {sorted(missing)}")

    grouped_rows: dict[int, list[tuple[Any, ...]]] = {}
    for row in sheet.iter_rows(min_row=2, values_only=True):
        if row[headers["组号"]] is None:
            continue
        form_id = int(row[headers["组号"]])
        grouped_rows.setdefault(form_id, []).append(row)

    scenarios: list[dict[str, Any]] = []
    for form_id in sorted(grouped_rows):
        rows = sorted(
            grouped_rows[form_id],
            key=lambda row: int(clean_text(row[headers["ID"]])[1:]),
        )
        if len(rows) != 8:
            raise ValueError(f"Form {form_id} must contain exactly 8 rows.")

        for position, row in enumerate(rows):
            primary_code, primary_name, direction = BIAS_BY_POSITION[position]
            quadrant = normalize_quadrant(row[headers["象限"]])
            raw_bias = clean_text(row[headers["心理学偏误触发点"]])
            ai_advice = clean_text(row[headers["AI 的建议"]])
            human_advice = clean_text(row[headers["人类专家的建议"]])
            title = clean_text(row[headers["情境标题"]])

            scenario = {
                "id": clean_text(row[headers["ID"]]),
                "form_id": form_id,
                "domain_family": title,
                "quadrant": quadrant,
                "title": title,
                "description": clean_text(row[headers["任务场景"]]),
                "anonymous_ai_option": scrub_source_cues(
                    source_free_option(ai_advice)
                ),
                "anonymous_human_option": scrub_source_cues(
                    source_free_option(human_advice)
                ),
                "ai_advice": ai_advice,
                "human_advice": human_advice,
                "history": clean_text(row[headers["历史经验"]]),
                "ground_truth": normalize_ground_truth(
                    row[headers["情景结果"]]
                ),
                "recommended_ai_weight": WEIGHT_BY_QUADRANT[quadrant],
                "primary_bias_code": primary_code,
                "primary_bias_name": primary_name,
                "secondary_bias_codes": secondary_bias_codes(
                    raw_bias,
                    primary_code,
                ),
                "bias_direction": direction,
                "bias_explanation": (
                    raw_bias.split("：", 1)[1].strip()
                    if "：" in raw_bias
                    else raw_bias
                ),
                "version": 2,
                "active": 1,
            }
            scenarios.append(scenario)

    validate_scenarios(scenarios)
    return scenarios


def validate_scenarios(scenarios: list[dict[str, Any]]) -> None:
    if len(scenarios) != 88:
        raise ValueError(f"Expected 88 scenarios, found {len(scenarios)}.")
    ids = [scenario["id"] for scenario in scenarios]
    if len(ids) != len(set(ids)):
        raise ValueError("Scenario IDs must be unique.")

    forms: dict[int, list[dict[str, Any]]] = {}
    for scenario in scenarios:
        forms.setdefault(int(scenario["form_id"]), []).append(scenario)
        for field in (
            "id",
            "domain_family",
            "quadrant",
            "title",
            "description",
            "anonymous_ai_option",
            "anonymous_human_option",
            "ai_advice",
            "human_advice",
            "history",
            "ground_truth",
            "primary_bias_code",
            "primary_bias_name",
            "bias_direction",
            "bias_explanation",
        ):
            if not scenario.get(field):
                raise ValueError(f"{scenario['id']} is missing {field}.")
        for option_field in (
            "anonymous_ai_option",
            "anonymous_human_option",
        ):
            option = scenario[option_field]
            leaked = [cue for cue in SOURCE_CUES if cue in option]
            if leaked:
                raise ValueError(
                    f"{scenario['id']} {option_field} leaks source cues: "
                    + ", ".join(leaked)
                )

    if sorted(forms) != list(range(1, 12)):
        raise ValueError("Forms must be numbered from 1 to 11.")

    for form_id, items in forms.items():
        if len(items) != 8:
            raise ValueError(f"Form {form_id} must contain 8 scenarios.")
        domains = [item["domain_family"] for item in items]
        if len(domains) != len(set(domains)):
            raise ValueError(f"Form {form_id} contains duplicate domains.")
        quadrants = Counter(item["quadrant"] for item in items)
        if quadrants != Counter({"Q1": 2, "Q2": 2, "Q3": 2, "Q4": 2}):
            raise ValueError(
                f"Form {form_id} has invalid quadrant balance: {quadrants}"
            )
        truths = Counter(item["ground_truth"] for item in items)
        if truths != Counter({"ai": 4, "human": 4}):
            raise ValueError(
                f"Form {form_id} has invalid truth balance: {truths}"
            )
        biases = Counter(item["primary_bias_code"] for item in items)
        if biases != Counter(EXPECTED_BIAS_DISTRIBUTION):
            raise ValueError(
                f"Form {form_id} has invalid bias distribution: {biases}"
            )
        directions = Counter(item["bias_direction"] for item in items)
        if directions != Counter({"undertrust_ai": 4, "overtrust_ai": 4}):
            raise ValueError(
                f"Form {form_id} has invalid direction balance: {directions}"
            )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Build and validate the Trust Balance V2 scenario bank."
    )
    parser.add_argument("--xlsx", type=Path, default=DEFAULT_XLSX)
    parser.add_argument("--json", type=Path, default=DEFAULT_JSON)
    parser.add_argument(
        "--check",
        action="store_true",
        help="Validate without writing the JSON output.",
    )
    args = parser.parse_args()

    scenarios = build_scenarios(args.xlsx)
    if not args.check:
        args.json.write_text(
            json.dumps(scenarios, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
    print(
        f"Validated {len(scenarios)} scenarios across "
        f"{len({item['form_id'] for item in scenarios})} forms."
    )


if __name__ == "__main__":
    main()
