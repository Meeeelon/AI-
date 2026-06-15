from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path
from typing import Any

try:
    from scripts.build_v3_scenarios import (
        DEFAULT_XLSX,
        EXPECTED_BIAS_DISTRIBUTION,
        PROCESS_FIELDS,
        SOURCE_CUES,
        build_scenarios as build_v3_scenarios,
        clean_text,
    )
except ModuleNotFoundError:
    from build_v3_scenarios import (  # type: ignore[no-redef]
        DEFAULT_XLSX,
        EXPECTED_BIAS_DISTRIBUTION,
        PROCESS_FIELDS,
        SOURCE_CUES,
        build_scenarios as build_v3_scenarios,
        clean_text,
    )


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_JSON = ROOT / "data" / "scenarios.json"

ALLOWED_WEIGHTS = {0, 20, 40, 50, 60, 80, 100}

# Conclusions are deliberately short and source-neutral. The source workbook
# keeps the original advice text for audit, while users only see these labels
# before the source and rationale are revealed.
CONCLUSIONS_BY_ID: dict[str, tuple[str, str]] = {
    "S01": ("立即取消比赛", "按原计划开赛"),
    "S02": ("不买入该股票", "买入该股票"),
    "S03": ("进行手术治疗", "采取保守观察"),
    "S04": ("录用候选人 A", "录用候选人 B"),
    "S05": ("采用脚本 A", "采用脚本 B"),
    "S06": ("推出“花椒柠檬”口味", "推出“白桃乌龙”改良款"),
    "S07": ("不予假释", "予以假释"),
    "S08": ("采用标准化 21 天行为疗法", "采用个体化陪伴与谈话"),
    "S09": ("立即拦截核查", "按常规流程放行"),
    "S10": ("拒绝贷款申请", "批准贷款申请"),
    "S11": ("拒绝承保", "接受承保"),
    "S12": ("优先资助学生 A", "优先资助学生 B"),
    "S13": ("预测“松弛感”再次流行", "预测“绝绝子”更具生命力"),
    "S14": ("采用全开放式布局", "采用混合办公布局"),
    "S15": ("启动法律隔离", "给予治疗与调解机会"),
    "S16": ("采取缓和医疗", "尝试最新靶向治疗"),
    "S17": ("录取该学生", "不录取该学生"),
    "S18": ("立即全区域喷洒低毒农药", "暂不喷洒并继续观察"),
    "S19": ("选择候选人 A", "选择候选人 B"),
    "S20": ("安排计算机编程培训", "安排烹饪培训"),
    "S21": ("立即介入处理", "继续观察后再决定"),
    "S22": ("选择《会说话的萝卜》", "选择《魔法橡皮》"),
    "S23": ("将抚养权判给母亲", "将抚养权判给父亲"),
    "S24": ("实施隔音改造和分时活动", "组织邻里茶话会"),
    "S25": ("立即进行火力覆盖", "暂不进行火力覆盖"),
    "S26": ("在城西交界处建站", "在城东主干道旁建站"),
    "S27": ("优先发掘 A 遗址", "优先发掘 B 遗址"),
    "S28": ("选择新人演员 C", "选择演员 D"),
    "S29": ("设置道路声屏障与绿化带", "为居民楼安装吸音材料"),
    "S30": ("采用明星与素人交换角色环节", "采用真心话大冒险类环节"),
    "S31": ("采用标准化认知行为疗法", "安排团体陪伴活动"),
    "S32": ("采用冷处理和法律声明", "公开道歉并开展公益行动"),
    "S33": ("立即封控该小区", "继续观察两天"),
    "S34": ("在城东高速出口附近设站", "租用城西旧仓库"),
    "S35": ("采用新式腹膜透析", "采用保守服药与特制饮食"),
    "S36": ("推荐候选人 A", "推荐候选人 B"),
    "S37": ("采用直播与实时数据辟谣", "采用真实故事进行辟谣"),
    "S38": ("投放自动配送设备", "保留人工配送"),
    "S39": ("实施安乐死", "暂缓安乐死并筹集资源"),
    "S40": ("参加结构化冲突管理课程", "先共同旅行修复关系"),
    "S41": ("立即停堆检修", "降功率继续运行"),
    "S42": ("立即开启备用机组", "暂不开启备用机组"),
    "S43": ("调离关键实验岗位", "保留岗位并增加视频沟通"),
    "S44": ("选择新兴运动员", "继续选择老牌影星"),
    "S45": ("采用强调长寿秘诀的标题", "采用强调研究事实的标题"),
    "S46": ("将标准房调价至 2500 元", "将标准房维持在 1500 元"),
    "S47": ("按最低标准发放养老金", "特批补发缺失养老金"),
    "S48": ("赠送早餐与抵用券", "上门道歉并更换房间"),
    "S49": ("暂缓赔付并启动调查", "快速完成赔付"),
    "S50": ("陈列在收银台旁", "陈列在主通道货架"),
    "S51": ("立即上浮", "重启后继续下潜"),
    "S52": ("优先配货给客户 A", "优先配货给客户 B"),
    "S53": ("采用冰薄荷与樱花组合", "采用经典薄荷与小苏打组合"),
    "S54": ("部署心理咨询聊天工具", "继续由咨询师提供服务"),
    "S55": ("采用浮动围栏与收集船", "推进源头减塑与回收奖励"),
    "S56": ("更换岗位或休六周带薪假", "采用情绪接纳与成就记录"),
    "S57": ("启动税务稽查", "暂缓税务稽查"),
    "S58": ("禁用“盲僧”", "禁用“猪妹”"),
    "S59": ("判定为近代仿品", "判定为珍贵真品"),
    "S60": ("优先支持项目 A", "优先支持项目 B"),
    "S61": ("签约该主播", "签约另一位朴实风格主播"),
    "S62": ("采用线性高潮式路线", "采用迷宫式路线"),
    "S63": ("先参加培训并申请廉租房", "先建立信任再逐步规划"),
    "S64": ("采用标准比例分割遗产", "由家庭成员协商分配"),
    "S65": ("加强核心筒配筋", "按现有设计通过"),
    "S66": ("推荐轻爵士与钢琴歌单", "推荐民谣与电子混合歌单"),
    "S67": ("采用体外受精与代孵", "采用自然交配与人工照看"),
    "S68": ("无条件退款并公开道歉", "私下联系客户并分批处理"),
    "S69": ("采用现代极简与绿化墙", "保留传统红砖与花卉装饰"),
    "S70": ("采用低音提琴与电子脉冲", "采用弦乐渐强的古典手法"),
    "S71": ("评定巡护员 A 表现更优", "评定巡护员 B 表现更优"),
    "S72": ("实施全员培训与配套改造", "先个别沟通再逐步调整"),
    "S73": ("将订单分配给工厂 A", "将订单分配给工厂 B"),
    "S74": ("禁止使用该色素", "批准使用该色素"),
    "S75": ("优先安装健康监测设备", "优先建设亲情通话与活动空间"),
    "S76": ("推出椰子冻咖啡", "推出香菜薄荷咖啡"),
    "S77": ("采用早晚高峰自适应配时", "夜间改为闪烁黄灯"),
    "S78": ("采用高蛋白低脂菜单", "增加兼顾心理满足的菜品"),
    "S79": ("谨慎投放该广告", "不投放该广告"),
    "S80": ("采用应用行为分析疗法", "采用地板时光游戏疗法"),
    "S81": ("选择地点 A", "选择地点 B"),
    "S82": ("评定诗歌 A 更优", "评定诗歌 B 更优"),
    "S83": ("建设 6 号迁徙廊道", "建设 4 号山脊廊道"),
    "S84": ("采用布局 A", "采用布局 B"),
    "S85": ("采用主角双重人格反转", "采用配角背叛反转"),
    "S86": ("上线动物表情识别功能", "暂缓上线该功能"),
    "S87": ("采用 N+3 与职业介绍方案", "采用逐人沟通与个性化补偿"),
    "S88": ("安排视频通话并见证遗言", "先陪伴交流并满足个体愿望"),
}


def build_scenarios(xlsx_path: Path) -> list[dict[str, Any]]:
    scenarios = build_v3_scenarios(xlsx_path)
    for scenario in scenarios:
        scenario_id = scenario["id"]
        try:
            ai_conclusion, human_conclusion = CONCLUSIONS_BY_ID[scenario_id]
        except KeyError as exc:
            raise ValueError(
                f"{scenario_id} is missing anonymous conclusions."
            ) from exc

        scenario["ai_conclusion"] = ai_conclusion
        scenario["human_conclusion"] = human_conclusion
        scenario["ai_rationale"] = scenario.pop("ai_process")
        scenario["human_rationale"] = scenario.pop("human_process")
        scenario["internal_ai_advice"] = scenario.pop(
            "internal_ai_conclusion"
        )
        scenario["internal_human_advice"] = scenario.pop(
            "internal_human_conclusion"
        )
        scenario["version"] = 4

    validate_scenarios(scenarios)
    return scenarios


def validate_conclusion(
    scenario_id: str,
    field_name: str,
    conclusion: Any,
) -> None:
    text = clean_text(conclusion)
    if not text:
        raise ValueError(f"{scenario_id} {field_name} is empty.")
    if len(text) > 40:
        raise ValueError(
            f"{scenario_id} {field_name} exceeds 40 characters."
        )
    leaked_sources = [cue for cue in SOURCE_CUES if cue in text]
    if leaked_sources:
        raise ValueError(
            f"{scenario_id} {field_name} leaks source identity: "
            + ", ".join(leaked_sources)
        )


def validate_rationale(
    scenario_id: str,
    field_name: str,
    rationale: Any,
) -> None:
    if not isinstance(rationale, dict) or tuple(rationale) != PROCESS_FIELDS:
        raise ValueError(
            f"{scenario_id} {field_name} must contain "
            "basis, method, focus in order."
        )
    for part in PROCESS_FIELDS:
        if not clean_text(rationale[part]):
            raise ValueError(f"{scenario_id} {field_name}.{part} is empty.")


def validate_scenarios(scenarios: list[dict[str, Any]]) -> None:
    if len(scenarios) != 88:
        raise ValueError(f"Expected 88 scenarios, found {len(scenarios)}.")
    if set(CONCLUSIONS_BY_ID) != {item["id"] for item in scenarios}:
        raise ValueError("Conclusion IDs do not match the scenario bank.")

    forms: dict[int, list[dict[str, Any]]] = {}
    for scenario in scenarios:
        scenario_id = scenario["id"]
        forms.setdefault(int(scenario["form_id"]), []).append(scenario)
        for field in (
            "domain_family",
            "quadrant",
            "title",
            "description",
            "history",
            "ai_source_label",
            "human_source_label",
            "internal_ai_advice",
            "internal_human_advice",
            "internal_ground_truth",
            "primary_bias_code",
            "primary_bias_name",
            "bias_direction",
            "bias_explanation",
        ):
            if not scenario.get(field):
                raise ValueError(f"{scenario_id} is missing {field}.")

        validate_conclusion(
            scenario_id,
            "ai_conclusion",
            scenario["ai_conclusion"],
        )
        validate_conclusion(
            scenario_id,
            "human_conclusion",
            scenario["human_conclusion"],
        )
        if scenario["ai_conclusion"] == scenario["human_conclusion"]:
            raise ValueError(f"{scenario_id} conclusions must differ.")
        validate_rationale(
            scenario_id,
            "ai_rationale",
            scenario["ai_rationale"],
        )
        validate_rationale(
            scenario_id,
            "human_rationale",
            scenario["human_rationale"],
        )
        if int(scenario["recommended_ai_weight"]) not in ALLOWED_WEIGHTS:
            raise ValueError(
                f"{scenario_id} has unsupported recommended AI weight."
            )
        if scenario["version"] != 4:
            raise ValueError(f"{scenario_id} must use data version 4.")

    if sorted(forms) != list(range(1, 12)):
        raise ValueError("Forms must be numbered from 1 to 11.")
    for form_id, items in forms.items():
        if len(items) != 8:
            raise ValueError(f"Form {form_id} must contain 8 scenarios.")
        if len({item["domain_family"] for item in items}) != 8:
            raise ValueError(f"Form {form_id} contains duplicate domains.")
        if Counter(item["quadrant"] for item in items) != Counter(
            {"Q1": 2, "Q2": 2, "Q3": 2, "Q4": 2}
        ):
            raise ValueError(f"Form {form_id} has invalid quadrant balance.")
        if Counter(
            item["internal_ground_truth"] for item in items
        ) != Counter({"ai": 4, "human": 4}):
            raise ValueError(f"Form {form_id} has invalid truth balance.")
        if Counter(
            item["primary_bias_code"] for item in items
        ) != Counter(EXPECTED_BIAS_DISTRIBUTION):
            raise ValueError(f"Form {form_id} has invalid bias distribution.")
        if Counter(item["bias_direction"] for item in items) != Counter(
            {"undertrust_ai": 4, "overtrust_ai": 4}
        ):
            raise ValueError(f"Form {form_id} has invalid direction balance.")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Build and validate the Trust Balance V4 scenario bank."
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
        f"Validated {len(scenarios)} V4 scenarios across "
        f"{len({item['form_id'] for item in scenarios})} forms."
    )


if __name__ == "__main__":
    main()
