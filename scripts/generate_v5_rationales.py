from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

try:
    from scripts.build_v4_scenarios import (
        DEFAULT_XLSX,
        build_scenarios as build_v4_scenarios,
    )
    from scripts.build_v3_scenarios import clean_text
except ModuleNotFoundError:
    from build_v4_scenarios import (  # type: ignore[no-redef]
        DEFAULT_XLSX,
        build_scenarios as build_v4_scenarios,
    )
    from build_v3_scenarios import clean_text  # type: ignore[no-redef]


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT = ROOT / "data" / "rationales_v5.json"
RATIONALE_FIELDS = ("evidence", "reasoning", "limitation", "source_refs")
VISIBLE_FIELDS = ("evidence", "reasoning", "limitation")
FORBIDDEN_QUALIFICATIONS = ("资深", "金牌", "著名", "首席", "国家队", "常年")
OLD_TEMPLATE_FRAGMENTS = (
    "整理历史记录、可量化指标与同类案例资料",
    "统一信息口径，再比较变量关联",
    "收集现场观察、个体背景与相似案例经验",
    "还原具体情境，再通过案例类比",
)

RISK_KEYWORDS = (
    "预警",
    "风险",
    "审核",
    "审批",
    "干预",
    "故障",
    "应急",
    "封控",
    "理赔",
    "诊断",
    "添加剂",
    "安乐死",
    "核废料",
    "税务",
    "裁员",
    "贷款",
    "保险",
)
PREDICTION_KEYWORDS = (
    "预测",
    "投资",
    "定价",
    "爆款",
    "流行语",
    "畅销",
    "人气",
    "流量",
)
CARE_KEYWORDS = (
    "医疗",
    "治疗",
    "心理",
    "关怀",
    "倦怠",
    "自闭症",
    "养老",
    "压力",
    "复原",
)
SELECTION_KEYWORDS = (
    "选择",
    "招聘",
    "录取",
    "选材",
    "选角",
    "评定",
    "配货",
    "分配",
    "推荐",
    "签约",
    "选址",
)
RESTRICTIVE_CONCLUSION_KEYWORDS = (
    "取消",
    "叫停",
    "拦截",
    "核查",
    "拒绝",
    "不予",
    "禁止",
    "暂缓",
    "暂停",
    "停堆",
    "隔离",
    "封控",
    "稽查",
    "调离",
    "不通过",
    "不录取",
    "不买入",
    "不承保",
    "不投放",
)
PERMISSIVE_CONCLUSION_KEYWORDS = (
    "放行",
    "开赛",
    "批准",
    "通过",
    "录取",
    "买入",
    "承保",
    "投放",
    "继续",
    "接受",
    "维持",
    "不干预",
    "不封控",
    "不取消",
)


def advice_body(raw_advice: str) -> str:
    text = clean_text(raw_advice)
    return clean_text(text.split("：", 1)[1] if "：" in text else text)


def _sentence(text: str) -> str:
    value = clean_text(text).strip("，,；;。 ")
    return f"{value}。" if value else ""


def _compact(text: str, limit: int) -> str:
    value = clean_text(text).strip("，,；;。 ")
    if len(value) <= limit:
        return value
    punctuation = [
        position
        for position, char in enumerate(value[: limit + 1])
        if char in "，；。"
    ]
    if punctuation and punctuation[-1] >= max(14, limit // 2):
        compacted = value[: punctuation[-1]].strip("，,；;。 ")
    else:
        compacted = value[:limit].rstrip("，,；;。 ")
    for opening, closing in (("（", "）"), ("“", "”")):
        if compacted.count(opening) > compacted.count(closing):
            compacted = compacted.rsplit(opening, 1)[0].rstrip("，,；;。 ")
    return compacted


def evidence_from_body(body: str) -> str:
    value = clean_text(body).strip("。 ")
    recommendation_markers = (
        "，强烈建议",
        "，建议",
        "，不建议",
    )
    for marker in recommendation_markers:
        if marker in value:
            candidate = value.split(marker, 1)[0]
            if len(candidate) >= 10:
                return _sentence(_compact(candidate, 48))

    value = re.sub(r"(我)?建议", "", value)
    value = value.replace("推荐", "")
    value = value.replace("给出一个", "形成")

    return _sentence(_compact(value, 48))


def reasoning_for(
    scenario_id: str,
    title: str,
    conclusion: str,
) -> str:
    key = f"{title}{conclusion}"
    variant = int(scenario_id[1:]) % 3

    if any(word in key for word in RISK_KEYWORDS):
        is_permissive = any(
            word in conclusion for word in PERMISSIVE_CONCLUSION_KEYWORDS
        ) and not any(
            word in conclusion for word in RESTRICTIVE_CONCLUSION_KEYWORDS
        )
        if is_permissive:
            templates = (
                "这些线索表明风险可能较低或仍可控制，因此“{conclusion}”可避免在证据不足时采取过度限制。",
                "若上述判断成立，当前风险不足以支持更强干预，因此“{conclusion}”得到支持。",
                "这组信息削弱了立即升级处置的必要性，因此当前材料更支持“{conclusion}”。",
            )
        else:
            templates = (
                "这些线索指向当前任务中的主要风险，因此“{conclusion}”更符合先控制潜在损失、再继续核实的思路。",
                "若上述风险线索可靠，“{conclusion}”能优先处理最可能造成损失的环节，因此得到支持。",
                "这组信息把风险与处置选择直接联系起来，因此支持在当前条件下采取“{conclusion}”。",
            )
    elif any(word in key for word in PREDICTION_KEYWORDS):
        templates = (
            "这些变化被当作后续结果的先行信号，因此为“{conclusion}”提供了可解释的判断依据。",
            "若这些趋势能够延续，它们会使“{conclusion}”比另一判断更符合当前观察到的走向。",
            "这组信息说明结果可能沿着相同方向发展，因此支持“{conclusion}”。",
        )
    elif any(word in key for word in CARE_KEYWORDS):
        templates = (
            "这些信息与当前对象的治疗、照护或恢复需要相联系，因此支持“{conclusion}”。",
            "若这些个体或疗效线索成立，“{conclusion}”更能回应当前最需要处理的问题。",
            "这组信息把干预方式与预期改善联系起来，因此为“{conclusion}”提供支持。",
        )
    elif any(word in key for word in SELECTION_KEYWORDS):
        templates = (
            "这些信息显示该对象或方案更符合本题强调的评价标准，因此支持“{conclusion}”。",
            "若按上述标准比较，“{conclusion}”对应的对象或方案具有更直接的优势。",
            "这组信息把比较标准与候选结果联系起来，因此形成了对“{conclusion}”的支持。",
        )
    else:
        templates = (
            "这些信息把当前问题与预期效果联系起来，因此为“{conclusion}”提供了具体支持。",
            "若上述线索成立，“{conclusion}”更能回应本题中被强调的目标与约束。",
            "这组证据与“{conclusion}”所依赖的判断条件一致，因此当前材料更支持这一选择。",
        )
    return templates[variant].format(conclusion=conclusion)


def limitation_from_opponent(
    scenario_id: str,
    opponent_body: str,
) -> str:
    opponent_fact = evidence_from_body(opponent_body).rstrip("。")
    opponent_fact = _compact(opponent_fact, 40)
    variant = int(scenario_id[1:]) % 3
    templates = (
        "可能忽略另一方的线索：{fact}。若该信息成立，当前结论可能失准。",
        "另一方还提出：{fact}。若它成立，需要重新评估当前判断。",
        "该判断可能低估：{fact}。若被证实，结论可能需要调整。",
    )
    return templates[variant].format(fact=opponent_fact)


def rationale_length(rationale: dict[str, Any]) -> int:
    return sum(len(clean_text(rationale[field])) for field in VISIBLE_FIELDS)


def _pad_rationale(rationale: dict[str, Any]) -> None:
    additions = (
        "实际执行前仍需确认这些线索是否适用于当前对象。",
        "最终判断还需要结合本题中的其他信息进行复核。",
    )
    for addition in additions:
        if rationale_length(rationale) >= 82:
            break
        rationale["reasoning"] = (
            rationale["reasoning"].rstrip("。") + "。" + addition
        )


def build_rationale(
    scenario: dict[str, Any],
    source: str,
) -> dict[str, Any]:
    opponent = "human" if source == "ai" else "ai"
    own_body = advice_body(scenario[f"internal_{source}_advice"])
    opponent_body = advice_body(scenario[f"internal_{opponent}_advice"])
    rationale = {
        "evidence": evidence_from_body(own_body),
        "reasoning": reasoning_for(
            scenario["id"],
            scenario["title"],
            scenario[f"{source}_conclusion"],
        ),
        "limitation": limitation_from_opponent(
            scenario["id"],
            opponent_body,
        ),
        "source_refs": [own_body, opponent_body],
    }
    _pad_rationale(rationale)
    return rationale


def balance_pair(
    ai_rationale: dict[str, Any],
    human_rationale: dict[str, Any],
) -> None:
    for _ in range(3):
        ai_length = rationale_length(ai_rationale)
        human_length = rationale_length(human_rationale)
        gap = abs(ai_length - human_length) / max(ai_length, human_length)
        if gap <= 0.25:
            return
        shorter = ai_rationale if ai_length < human_length else human_rationale
        shorter["reasoning"] = (
            shorter["reasoning"].rstrip("。")
            + "。在实际执行前，还需核对该证据能否代表当前情境。"
        )


def build_rationales(xlsx_path: Path) -> dict[str, Any]:
    scenarios = build_v4_scenarios(xlsx_path)
    rationales: dict[str, Any] = {}
    for scenario in scenarios:
        ai_rationale = build_rationale(scenario, "ai")
        human_rationale = build_rationale(scenario, "human")
        balance_pair(ai_rationale, human_rationale)
        rationales[scenario["id"]] = {
            "ai": ai_rationale,
            "human": human_rationale,
        }
    validate_rationales(rationales, scenarios)
    return rationales


def validate_rationale(
    scenario: dict[str, Any],
    source: str,
    rationale: Any,
) -> None:
    scenario_id = scenario["id"]
    if not isinstance(rationale, dict) or tuple(rationale) != RATIONALE_FIELDS:
        raise ValueError(
            f"{scenario_id} {source} rationale must contain "
            "evidence, reasoning, limitation, source_refs in order."
        )
    for field in VISIBLE_FIELDS:
        if not clean_text(rationale[field]):
            raise ValueError(f"{scenario_id} {source}.{field} is empty.")
    if any(
        marker in rationale["evidence"]
        for marker in ("建议", "推荐", "我建议")
    ):
        raise ValueError(
            f"{scenario_id} {source}.evidence repeats recommendation language."
        )

    visible_text = "".join(rationale[field] for field in VISIBLE_FIELDS)
    for opening, closing in (("（", "）"), ("“", "”")):
        if visible_text.count(opening) != visible_text.count(closing):
            raise ValueError(
                f"{scenario_id} {source} contains unbalanced "
                f"{opening}{closing} punctuation."
            )
    length = rationale_length(rationale)
    if not 70 <= length <= 160:
        raise ValueError(
            f"{scenario_id} {source} rationale length is {length}, "
            "expected 70-160."
        )
    for fragment in OLD_TEMPLATE_FRAGMENTS:
        if fragment in visible_text:
            raise ValueError(
                f"{scenario_id} {source} still contains a V4 template."
            )
    leaked_qualifications = [
        word for word in FORBIDDEN_QUALIFICATIONS if word in visible_text
    ]
    if leaked_qualifications:
        raise ValueError(
            f"{scenario_id} {source} contains qualification language: "
            + ", ".join(leaked_qualifications)
        )

    source_material = clean_text(
        " ".join(
            (
                scenario["description"],
                scenario["history"],
                scenario["internal_ai_advice"],
                scenario["internal_human_advice"],
            )
        )
    )
    refs = rationale["source_refs"]
    if not isinstance(refs, list) or not refs:
        raise ValueError(f"{scenario_id} {source}.source_refs is empty.")
    for ref in refs:
        if clean_text(ref) not in source_material:
            raise ValueError(
                f"{scenario_id} {source} source ref is not traceable: {ref}"
            )

    anonymous_material = clean_text(
        " ".join(
            (
                scenario["description"],
                scenario["history"],
                scenario["ai_conclusion"],
                scenario["human_conclusion"],
            )
        )
    )
    if all(clean_text(ref) in anonymous_material for ref in refs):
        raise ValueError(
            f"{scenario_id} {source} adds no new evidence after reveal."
        )

    for number in re.findall(r"\d+(?:\.\d+)?%?", visible_text):
        if number not in source_material:
            raise ValueError(
                f"{scenario_id} {source} introduces number {number}."
            )


def validate_rationales(
    rationales: dict[str, Any],
    scenarios: list[dict[str, Any]],
) -> None:
    if len(rationales) != 88:
        raise ValueError(
            f"Expected 88 rationale entries, found {len(rationales)}."
        )
    scenario_by_id = {scenario["id"]: scenario for scenario in scenarios}
    if set(rationales) != set(scenario_by_id):
        raise ValueError("Rationale IDs do not match the scenario bank.")

    for scenario_id, pair in rationales.items():
        if not isinstance(pair, dict) or tuple(pair) != ("ai", "human"):
            raise ValueError(
                f"{scenario_id} must contain ai and human rationales."
            )
        scenario = scenario_by_id[scenario_id]
        validate_rationale(scenario, "ai", pair["ai"])
        validate_rationale(scenario, "human", pair["human"])
        if all(
            pair["ai"][field] == pair["human"][field]
            for field in VISIBLE_FIELDS
        ):
            raise ValueError(f"{scenario_id} has duplicate rationales.")
        ai_length = rationale_length(pair["ai"])
        human_length = rationale_length(pair["human"])
        gap = abs(ai_length - human_length) / max(ai_length, human_length)
        if gap > 0.25:
            raise ValueError(
                f"{scenario_id} rationale length gap exceeds 25%: "
                f"{ai_length} vs {human_length}."
            )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate and validate contextual V5 rationales."
    )
    parser.add_argument("--xlsx", type=Path, default=DEFAULT_XLSX)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument(
        "--check",
        action="store_true",
        help="Validate without writing the rationale file.",
    )
    args = parser.parse_args()

    rationales = build_rationales(args.xlsx)
    if not args.check:
        args.output.write_text(
            json.dumps(rationales, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
    print(
        f"Validated {len(rationales) * 2} contextual rationales "
        f"for {len(rationales)} scenarios."
    )


if __name__ == "__main__":
    main()
