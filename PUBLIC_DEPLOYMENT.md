# 信任天平 V6 公网部署

项目已包含 `render.yaml`，可部署为单个 FastAPI Web Service。

启动命令：

```text
uvicorn app.main:app --host 0.0.0.0 --port $PORT
```

健康检查：

```text
GET /health
```

正常返回：

```json
{"status":"ok","version":"6.0","scenario_count":96,"form_count":12}
```

## 数据注意事项

- Demo 使用 SQLite，同一实例内 C/B 数据按模式和项目逻辑隔离。
- 免费托管平台可能清理本地磁盘，正式调研应使用持久磁盘或 PostgreSQL。
- 管理员口令只在项目创建响应中返回一次，应由项目负责人妥善保存。
- 参与者令牌只保存哈希，不保存浏览器原始匿名标识。
- 小于5人的统计分组仅作探索性展示。

本机临时公网演示仍可使用：

```powershell
.\run-public.ps1
```

脚本会通过 `localhost.run` 生成一个临时 HTTPS 地址。该地址仅在本机、
网页服务和隧道进程持续运行时有效，适合课堂演示和小组测试。

关闭：

```powershell
.\stop-public.ps1
```

需要长期稳定地址时，将项目推送到 GitHub 后，在 Render 中选择
`New +` → `Blueprint` 并连接仓库。仓库中的 `render.yaml` 已包含构建命令、
启动命令和健康检查。免费实例的 SQLite 文件可能被平台重置，正式收集调研
数据时应改用持久磁盘或 PostgreSQL。
