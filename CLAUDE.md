# Claude Code 项目说明

这是“信任天平 V6”FastAPI + SQLite + 原生 HTML/CSS/JS Demo。

## 核心流程

1. 第一阶段匿名选择结论 A/B 的支持比例。
2. 第二阶段揭示来源、具体证据和可折叠局限。
3. A/B 比例转换为 AI/人类基线，用户重新分配最终支持比例。
4. 8题后回答两道使用接受度题并生成报告。

公开 Reveal 接口不得返回内部 `reasoning`。第二阶段变化称为“信息揭示后调整”，
不能表述为纯来源标签效应。

## 双通道

- C端：匿名个人标识、允许复测、个人趋势和学习建议。
- B端：调研项目、人群字段、匿名令牌去重、项目统计后台。
- C/B 共用题库和评分引擎，但统计查询必须按 `mode`/`project_id` 隔离。
- B端未完成会话可重新开始；完成后同一参与者不得重复计入。

## 数据

- `data/source_v6.xlsx`：96题源资料。
- `data/scenarios.json`：运行时题库。
- `scripts/build_v6_scenarios.py`：导入与12组强校验。
- S91/S92/S95 仅调整测量元数据，使第12组与前11组同构。

## 运行与测试

```powershell
.\run.ps1
$base = Join-Path (Get-Location) '.runtime\pytest-v6'
New-Item -ItemType Directory -Force -Path $base | Out-Null
& '.\.venv\Scripts\python.exe' -m pytest -q --basetemp $base -p no:cacheprovider
```

主要模块：

- `app/database.py`：V6.1 数据架构、会话、项目、趋势和统计。
- `app/main.py`：公开 API。
- `app/services/scoring.py`：评分公式。
- `static/`：双通道单页界面。
