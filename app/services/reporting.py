from __future__ import annotations

from typing import Any


PROFILE_COPY = {
    "appropriate_reliance": "你能较好地区分任务条件，并在AI与人类判断之间保持校准。",
    "ai_cautious": "你对AI保持明显谨慎，部分场景中可能低估了数据和模型证据。",
    "technology_reliant": "你较容易被AI证据说服，需要进一步关注模型边界与责任归属。",
    "trust_swinger": "你的信任会随场景明显摆动，适合建立更稳定的证据检查标准。",
    "context_adaptive": "你会根据情境调整信任，但仍有一些触发点值得进一步观察。",
}


def build_report(result: dict[str, Any]) -> str:
    profile = result["profile"]
    top_names = "、".join(item["bias_name"] for item in result["top_biases"])
    shift = result["mean_information_shift"]
    if shift >= 5:
        shift_copy = "信息揭示后，你总体提高了对AI建议的支持。"
    elif shift <= -5:
        shift_copy = "信息揭示后，你总体降低了对AI建议的支持。"
    else:
        shift_copy = "信息揭示前后，你的总体判断相对稳定。"
    trigger_copy = (
        f"较明显的触发信号是：{top_names}。"
        if top_names
        else "本次未出现特别突出的单一触发信号。"
    )
    return (
        f"你的适当依赖画像为“{profile['name']}”。"
        f"{PROFILE_COPY[profile['code']]}{shift_copy}{trigger_copy}"
        "请把结果用于行为反思，而不是把它当作稳定心理诊断。"
    )
