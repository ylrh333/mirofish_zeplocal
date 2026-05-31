# Open Source Release Checklist

本清单用于把本地改版整理成可公开上传的 GitHub 仓库。建议公开仓库名为 `mirofish_zeplocal`。

## 项目说明

- 本项目基于 `666ghj/MiroFish` 修改。
- 公开仓库名：`mirofish_zeplocal`。
- 项目许可证保持为 `AGPL-3.0`。
- 主要改动：将 Zep Cloud 图谱能力替换为本地后端，默认使用 Neo4j + Qdrant + LLM API。

## 不能上传的路径

- `.env`
- `.env.local`
- `.env.development`
- `.env.test`
- `.env.production`
- `node_modules/`
- `frontend/node_modules/`
- `backend/.venv/`
- `backend/logs/`
- `backend/uploads/`
- `frontend/dist/`
- `frontend/.vite/`
- `data/`
- `参考/`
- `.claude/`
- `.vscode/`
- `*.log`
- `*.bak`
- `*.bak2`
- `*.bak3`
- `*.backup`
- `*.broken`

## 可以上传的配置文件

- `.env.example`

`.env.example` 只能保留占位值，不能包含真实 API Key、Token、密码或个人服务地址。

## 上传前检查命令

```bash
git status --short
git status --ignored --short
```

确认 `git status --short` 中没有出现上面“不能上传的路径”。

## OpenAI OSS 申请描述建议

可使用以下方向描述项目，不要夸大维护者身份：

```text
I maintain a fork of MiroFish that replaces the Zep Cloud dependency with a local graph backend based on Neo4j, Qdrant, and LLM extraction. The goal is to make MiroFish easier to self-host, reduce external service cost, and improve privacy for local simulations. I use Codex to maintain compatibility with upstream MiroFish, review graph-backend changes, generate tests, and automate release/documentation workflows.
```

## CI/CD 注意事项

本仓库默认不上传 GitHub Actions workflow。公开发布 Docker 镜像前，需要先确认镜像名称、仓库归属、token 权限和发布策略，再自行添加 CI/CD 配置。
