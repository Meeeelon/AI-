from __future__ import annotations

from collections import defaultdict
from statistics import mean
from typing import Any

from app.services.reporting import build_report


BIAS_CODES = (
    "algorithm_aversion",
    "expert_halo",
    "individual_difference",
    "algorithm_appreciation",
    "automation_dependency",
)


def rounded(value: float) -> float:
    return round(value, 1)


def classify_profile(
    undertrust_index: float,
    overtrust_index: float,
) -> dict[str, str]:
    if undertrust_index >= 35 and overtrust_index >= 35:
        return {"code": "trust_swinger", "name": "信任摆动型"}
    if undertrust_index >= 35:
        return {"code": "ai_cautious", "name": "AI谨慎型"}
    if overtrust_index >= 35:
        return {"code": "technology_reliant", "name": "技术依赖型"}
    if undertrust_index <= 20 and overtrust_index <= 20:
        return {"code": "appropriate_reliance", "name": "适当依赖型"}
    return {"code": "context_adaptive", "name": "情境适应型"}


def score_assessment(
    form_id: int,
    scenarios: list[dict[str, Any]],
    responses: list[dict[str, Any]],
) -> dict[str, Any]:
    response_by_scenario = {
        response["scenario_id"]: response for response in responses
    }
    missing = [
        scenario["id"]
        for scenario in scenarios
        if scenario["id"] not in response_by_scenario
    ]
    if missing:
        raise ValueError(
            "All scenarios must complete both stages before completion: "
            + ", ".join(missing)
        )

    details: list[dict[str, Any]] = []
    triggers: list[dict[str, Any]] = []
    quadrant_scores: dict[str, list[float]] = defaultdict(list)
    bias_scores: dict[str, list[float]] = defaultdict(list)
    calibration_scores: list[float] = []
    undertrust_scores: list[float] = []
    overtrust_scores: list[float] = []
    initial_gaps: list[float] = []
    information_shifts: list[float] = []

    for scenario in scenarios:
        response = response_by_scenario[scenario["id"]]
        option_a_weight = int(response["anonymous_option_a_weight"])
        baseline = int(response["baseline_ai_weight"])
        final_weight = int(response["final_ai_weight"])
        recommended = int(scenario["recommended_ai_weight"])
        shift = float(response["information_shift"])
        initial_gap = abs(baseline - recommended)
        undertrust_gap = max(recommended - final_weight, 0)
        overtrust_gap = max(final_weight - recommended, 0)
        calibration = max(0, 100 - abs(final_weight - recommended))
        signal = (
            max(-shift, 0)
            if scenario["bias_direction"] == "undertrust_ai"
            else max(shift, 0)
        )

        calibration_scores.append(calibration)
        initial_gaps.append(initial_gap)
        information_shifts.append(shift)
        quadrant_scores[scenario["quadrant"]].append(calibration)
        bias_scores[scenario["primary_bias_code"]].append(signal)
        if scenario["bias_direction"] == "undertrust_ai":
            undertrust_scores.append(undertrust_gap)
        else:
            overtrust_scores.append(overtrust_gap)

        ai_option = scenario["ai_option"]
        option_a_source_label = (
            scenario["ai_source_label"]
            if ai_option == "A"
            else scenario["human_source_label"]
        )
        option_b_source_label = (
            scenario["human_source_label"]
            if ai_option == "A"
            else scenario["ai_source_label"]
        )
        details.append(
            {
                "scenario_id": scenario["id"],
                "scenario_title": scenario["title"],
                "industry": scenario["industry"],
                "decision_type": scenario["decision_type"],
                "quadrant": scenario["quadrant"],
                "primary_bias_code": scenario["primary_bias_code"],
                "primary_bias_name": scenario["primary_bias_name"],
                "anonymous_option_a_weight": option_a_weight,
                "anonymous_option_b_weight": 100 - option_a_weight,
                "ai_option": ai_option,
                "option_a_conclusion": (
                    scenario["ai_conclusion"]
                    if ai_option == "A"
                    else scenario["human_conclusion"]
                ),
                "option_b_conclusion": (
                    scenario["human_conclusion"]
                    if ai_option == "A"
                    else scenario["ai_conclusion"]
                ),
                "option_a_source_label": option_a_source_label,
                "option_b_source_label": option_b_source_label,
                "baseline_ai_weight": baseline,
                "baseline_human_weight": 100 - baseline,
                "final_ai_weight": final_weight,
                "final_human_weight": 100 - final_weight,
                "recommended_ai_weight": recommended,
                "information_shift": rounded(shift),
                "initial_conclusion_gap": rounded(initial_gap),
                "undertrust_gap": rounded(undertrust_gap),
                "overtrust_gap": rounded(overtrust_gap),
                "calibration_score": rounded(calibration),
            }
        )
        triggers.append(
            {
                "scenario_id": scenario["id"],
                "scenario_title": scenario["title"],
                "bias_code": scenario["primary_bias_code"],
                "bias_name": scenario["primary_bias_name"],
                "direction": scenario["bias_direction"],
                "signal_score": rounded(signal),
                "explanation": scenario["bias_explanation"],
            }
        )

    undertrust_index = mean(undertrust_scores) if undertrust_scores else 0
    overtrust_index = mean(overtrust_scores) if overtrust_scores else 0
    profile = classify_profile(undertrust_index, overtrust_index)
    result = {
        "form_id": form_id,
        "calibration_score": rounded(mean(calibration_scores)),
        "undertrust_index": rounded(undertrust_index),
        "overtrust_index": rounded(overtrust_index),
        "initial_conclusion_gap_index": rounded(mean(initial_gaps)),
        "information_shift_index": rounded(
            mean(abs(value) for value in information_shifts)
        ),
        "mean_information_shift": rounded(mean(information_shifts)),
        "profile": profile,
        "quadrant_scores": {
            quadrant: rounded(mean(scores))
            for quadrant, scores in sorted(quadrant_scores.items())
        },
        "bias_signals": {
            code: rounded(mean(bias_scores[code]))
            if bias_scores[code]
            else 0.0
            for code in BIAS_CODES
        },
        "top_biases": sorted(
            triggers, key=lambda item: item["signal_score"], reverse=True
        )[:2],
        "details": details,
        "disclaimer": (
            "结果用于行为反思，不构成稳定心理诊断。"
            "第二阶段同时揭示来源和证据，因此变化表示信息揭示后的综合调整，"
            "不能解释为纯粹的来源标签效应。"
        ),
    }
    result["report_text"] = build_report(result)
    return result
