# 信任天平 V6

“信任天平”是一个两阶段 AI 决策信任测评 Demo：

1. 匿名状态下分配对结论 A/B 的支持比例。
2. 揭示 AI/人类来源、具体证据和可折叠的可能局限。
3. 将匿名比例转换为 AI/人类基线，再分配最终支持比例。
4. 区分低估 AI、过度依赖 AI、信息揭示后调整和使用接受度。

## V6 功能

- 96 个情境、12 组固定题卷，每组 8 题。
- 每组四象限各 2 题、低估/过度依赖各 4 题。
- 公开 Reveal 接口只返回 `evidence` 与 `limitation`；`reasoning` 仅内部保留。
- 情境包含 18 类行业和 10 类决策类型标签。
- To C：匿名个人复测、个人结果、学习建议和校准趋势。
- To B：项目口令、可选人群字段、单项目匿名去重和群体统计后台。
- 使用意愿与推荐意愿单独形成“整体使用接受度”。

## 启动

```powershell
.\setup.ps1
.\run.ps1
```

- 网页：`http://127.0.0.1:8000`
- 健康检查：`http://127.0.0.1:8000/health`
- API 文档：`http://127.0.0.1:8000/docs`

## 数据构建

源资料为 `data/source_v6.xlsx`。

```powershell
& '.\.venv\Scripts\python.exe' scripts\build_v6_scenarios.py
& '.\.venv\Scripts\python.exe' scripts\build_v6_scenarios.py --check
```

构建器会校验 96 题、12 组、领域唯一性、象限、偏误、方向和推荐权重分布。
数据库架构版本为 V6，检测到旧版本时会重新初始化，不迁移旧 Demo 记录。

## 测试

```powershell
$base = Join-Path (Get-Location) '.runtime\pytest-v6'
New-Item -ItemType Directory -Force -Path $base | Out-Null
& '.\.venv\Scripts\python.exe' -m pytest -q --basetemp $base -p no:cacheprovider
```

## 统计口径

- “AI 决策信任度”来自各题最终 AI 支持比例。
- “整体使用接受度”来自测试后的两道使用意愿题。
- 小于 5 名参与者的分组标记为探索性结果。
- 当前题库行业数量不均衡，不作为行业标准或常模。
