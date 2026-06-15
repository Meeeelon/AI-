# 信任天平 V6 快速开始

```powershell
.\setup.ps1
.\run.ps1
```

打开 `http://127.0.0.1:8000`。

首页有三个入口：

- 个人模式：直接复测并查看个人趋势。
- 调研参与者：输入项目编号或打开项目链接。
- 项目管理：创建项目、保存管理员口令、查看群体统计。

题库更新后先执行：

```powershell
& '.\.venv\Scripts\python.exe' scripts\build_v6_scenarios.py --check
```

完整说明见 `README.md`，公网部署见 `PUBLIC_DEPLOYMENT.md`。
