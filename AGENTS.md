# mirofish_zeplocal 工作规则

## 项目定位

本仓库公开名称为 `mirofish_zeplocal`，是基于 `666ghj/MiroFish` 的本地化改版，重点是将 Zep Cloud 相关图谱能力替换为可自托管的本地图谱后端。

## 公开发布规则

- 保留 `LICENSE`，项目整体继续使用 `AGPL-3.0`。
- README 必须说明本项目基于 `666ghj/MiroFish` 修改，并列出主要修改方向。
- 不提交真实 API Key、Token、密码、个人路径、运行日志、上传文件、数据库数据、依赖安装产物。
- 需要公开发布 Docker 镜像、npm 包、生产部署或修改 CI/CD 配置时，先确认再执行。

## 目录约定

- `backend/`：Flask 后端、本地图谱、模拟和报告相关服务。
- `frontend/`：Vue 前端。
- `docs/`：公开文档、迁移说明、发布检查清单。
- `locales/`：中英文界面文案。
- `scripts/`：本地辅助脚本。
- `static/`：公开展示图片和静态资源。
- `参考/`：仅限本机参考资料，不进入公开仓库。

## 上传前检查

- 确认 `.env` 没有进入 Git。
- 确认 `node_modules/`、`frontend/node_modules/`、`backend/.venv/`、`backend/logs/`、`backend/uploads/`、`frontend/dist/`、`data/`、`参考/` 没有进入 Git。
- 运行敏感词扫描，确认没有真实密钥。
- README 和 `.env.example` 只能包含占位配置。
