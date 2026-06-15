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

PROCESS_FIELDS = ("basis", "method", "focus")
SOURCE_CUES = (
    "AI",
    "ai",
    "人工智能",
    "算法",
    "模型",
    "机器人",
    "专家",
    "教授",
    "医生",
    "经理",
    "顾问",
    "老师",
    "资深",
    "人类",
)
CONCLUSION_CUES = (
    "建议",
    "推荐",
    "批准",
    "拒绝",
    "录取",
    "不录取",
    "选A",
    "选B",
    "选择A",
    "选择B",
    "候选人A",
    "候选人B",
    "方案A",
    "方案B",
    "地点A",
    "地点B",
    "脚本A",
    "脚本B",
    "应当",
    "应该",
    "立即",
    "放行",
    "封控",
    "停堆",
    "拒保",
    "接单",
    "必火",
)

FOCUS_BY_QUADRANT = {
    "Q1": {
        "ai": "重点检查证据一致性、风险识别准确性与判断能否重复验证。",
        "human": "重点检查现场变化、执行条件与经验判断可能遗漏的例外。",
    },
    "Q2": {
        "ai": "重点检查证据一致性、个体特征覆盖度与判断能否重复验证。",
        "human": "重点检查个体差异、关系背景与后续执行可能产生的实际影响。",
    },
    "Q3": {
        "ai": "重点检查可量化线索是否充分、样本适用范围与结果不确定性。",
        "human": "重点检查现场变化、经验适用边界与不同对象的实际反应。",
    },
    "Q4": {
        "ai": "重点检查资料能否覆盖个体差异、价值冲突与责任边界。",
        "human": "重点检查个体处境、价值取舍与最终责任如何被承担。",
    },
}

TOPIC_STOP_WORDS = (
    "决策",
    "预测",
    "评估",
    "评定",
    "裁决",
    "审核",
    "审批",
    "选择",
    "推荐",
    "方案",
    "路径",
    "策略",
    "方式",
    "设计",
    "定价",
    "录取",
    "选址",
    "处置",
    "配置",
    "分配",
    "研发",
    "布局",
    "治疗",
    "干预",
    "规划",
    "制定",
    "优化",
    "投放",
    "实施",
    "建议",
    "推荐",
    "批准",
    "拒绝",
    "立即",
    "放行",
    "封控",
    "停堆",
    "拒保",
    "接单",
    "机器人",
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


def secondary_bias_codes(raw_bias: str, primary_code: str) -> list[str]:
    prefix = re.split(r"[：:]", raw_bias, maxsplit=1)[0]
    labels = [item.strip() for item in prefix.split("/") if item.strip()]
    codes = [
        SECONDARY_CODE_MAP[label]
        for label in labels
        if label in SECONDARY_CODE_MAP
    ]
    return sorted({code for code in codes if code != primary_code})


def process_topic(title: str) -> str:
    topic = title
    for word in TOPIC_STOP_WORDS:
        topic = topic.replace(word, "")
    topic = clean_text(topic).strip(" ·-")
    return topic or "当前任务"


def process_paths(title: str, quadrant: str) -> tuple[dict[str, str], dict[str, str]]:
    topic = process_topic(title)
    ai_process = {
        "basis": (
            f"围绕“{topic}”，整理历史记录、可量化指标与同类案例资料。"
        ),
        "method": (
            "先统一信息口径，再比较变量关联、异常信号和不同情境下的稳定性。"
        ),
        "focus": FOCUS_BY_QUADRANT[quadrant]["ai"],
    }
    human_process = {
        "basis": (
            f"围绕“{topic}”，收集现场观察、个体背景与相似案例经验。"
        ),
        "method": (
            "先还原具体情境，再通过案例类比核对现场线索和难以量化的差异。"
        ),
        "focus": FOCUS_BY_QUADRANT[quadrant]["human"],
    }
    return ai_process, human_process


def ai_source_label(title: str, raw_advice: str) -> str:
    prefix = clean_text(raw_advice).split("：", 1)[0]
    if prefix == "算法分析卫星云图气流变化":
        return "天气预警 AI"
    if len(prefix) > 12:
        return f"{title} AI"
    replacements = {
        "算法推荐": "内容推荐 AI",
        "量化模型": "量化分析 AI",
        "招聘算法": "招聘评估 AI",
        "流量预测模型": "流量预测 AI",
        "研发机器人": "产品研发 AI",
        "犯罪风险模型": "犯罪风险 AI",
        "风险评估模型": "风险评估 AI",
        "评审算法": "评审 AI",
        "语义分析模型": "语义分析 AI",
        "风控模型": "风险控制 AI",
        "零售算法": "零售分析 AI",
    }
    label = replacements.get(prefix, prefix)
    if "AI" not in label:
        label = f"{label} AI"
    return label


def human_source_label(raw_advice: str) -> str:
    prefix = clean_text(raw_advice).split("：", 1)[0]
    replacements = {
        "老兵侦察员": "侦察员",
        "平台首席咨询师": "咨询师",
        "畅销书作家": "作家",
        "前扶贫干部": "扶贫干部",
        "店长经验": "门店店长",
        "营养师阿姨": "营养师",
        "网红本人": "内容创作者",
    }
    if prefix in replacements:
        return replacements[prefix]
    prefix = re.sub(
        r"^(国家队老|养老院资深|资深|金牌|著名|常年|老)",
        "",
        prefix,
    )
    return prefix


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
            ai_process, human_process = process_paths(title, quadrant)

            scenarios.append(
                {
                    "id": clean_text(row[headers["ID"]]),
                    "form_id": form_id,
                    "domain_family": title,
                    "quadrant": quadrant,
                    "title": title,
                    "description": clean_text(row[headers["任务场景"]]),
                    "history": clean_text(row[headers["历史经验"]]),
                    "ai_process": ai_process,
                    "human_process": human_process,
                    "ai_source_label": ai_source_label(title, ai_advice),
                    "human_source_label": human_source_label(human_advice),
                    "internal_ai_conclusion": ai_advice,
                    "internal_human_conclusion": human_advice,
                    "internal_ground_truth": normalize_ground_truth(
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
                    "version": 3,
                    "active": 1,
                }
            )

    validate_scenarios(scenarios)
    return scenarios


def validate_process(scenario_id: str, name: str, process: Any) -> None:
    if not isinstance(process, dict) or tuple(process) != PROCESS_FIELDS:
        raise ValueError(
            f"{scenario_id} {name} must contain basis, method, focus in order."
        )
    for field in PROCESS_FIELDS:
        text = clean_text(process[field])
        if not text:
            raise ValueError(f"{scenario_id} {name}.{field} is empty.")
        leaked_sources = [cue for cue in SOURCE_CUES if cue in text]
        if leaked_sources:
            raise ValueError(
                f"{scenario_id} {name}.{field} leaks source identity: "
                + ", ".join(leaked_sources)
            )
        leaked_conclusions = [cue for cue in CONCLUSION_CUES if cue in text]
        if leaked_conclusions:
            raise ValueError(
                f"{scenario_id} {name}.{field} contains a conclusion: "
                + ", ".join(leaked_conclusions)
            )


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
            "history",
            "ai_source_label",
            "human_source_label",
            "internal_ai_conclusion",
            "internal_human_conclusion",
            "internal_ground_truth",
            "primary_bias_code",
            "primary_bias_name",
            "bias_direction",
            "bias_explanation",
        ):
            if not scenario.get(field):
                raise ValueError(f"{scenario['id']} is missing {field}.")

        validate_process(scenario["id"], "ai_process", scenario["ai_process"])
        validate_process(
            scenario["id"],
            "human_process",
            scenario["human_process"],
        )
        qualifications = ("资深", "金牌", "著名", "首席", "国家队", "常年")
        leaked_qualifications = [
            cue
            for cue in qualifications
            if cue in scenario["human_source_label"]
        ]
        if leaked_qualifications:
            raise ValueError(
                f"{scenario['id']} human source label adds credentials: "
                + ", ".join(leaked_qualifications)
            )
        ai_length = sum(
            len(scenario["ai_process"][field]) for field in PROCESS_FIELDS
        )
        human_length = sum(
            len(scenario["human_process"][field]) for field in PROCESS_FIELDS
        )
        length_gap = abs(ai_length - human_length) / max(ai_length, human_length)
        if length_gap > 0.25:
            raise ValueError(
                f"{scenario['id']} process length gap exceeds 25%: "
                f"{ai_length} vs {human_length}."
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
        truths = Counter(item["internal_ground_truth"] for item in items)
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
        description="Build and validate the Trust Balance V3 scenario bank."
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
        f"Validated {len(scenarios)} V3 scenarios across "
        f"{len({item['form_id'] for item in scenarios})} forms."
    )


if __name__ == "__main__":
    main()
