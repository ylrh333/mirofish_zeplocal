# Deployment Guide

本文档说明用户从 GitHub 下载 `mirofish_zeplocal` 后如何部署运行。

不熟悉命令行的用户可以直接把 [AI_DEPLOYMENT_PROMPT.md](./AI_DEPLOYMENT_PROMPT.md) 交给本机 AI 编程助手，让 AI 按任务书自动部署。

本仓库默认不包含 GitHub Actions workflow。它不影响本地部署；自动构建和发布 Docker 镜像属于可选 CI/CD 能力。

## 方式一：源码部署

### 前置要求

- Node.js 18+
- Python 3.11 或 3.12
- uv
- Docker Desktop 或 Docker Engine

### 1. 获取代码

```bash
git clone https://github.com/<your-github-name>/mirofish_zeplocal.git
cd mirofish_zeplocal
```

### 2. 配置环境变量

```bash
cp .env.example .env
```

编辑 `.env`，至少填写 API Key。`NEO4J_PASSWORD` 可以先使用示例值，本机公开端口部署时建议改成自己的密码：

```env
LLM_API_KEY=replace_with_your_llm_api_key
LLM_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
LLM_MODEL_NAME=qwen-plus

GRAPH_BACKEND=local
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=mirofish_zeplocal
NEO4J_DATABASE=neo4j

QDRANT_URL=http://localhost:6333
QDRANT_COLLECTION_CHUNKS=mirofish_zeplocal_chunks

EMBEDDING_API_KEY=replace_with_your_embedding_api_key
EMBEDDING_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
EMBEDDING_MODEL_NAME=text-embedding-v3
```

如果使用远程 Qdrant，再填写 `QDRANT_API_KEY`。

### 3. 启动本地图谱服务

```bash
docker compose -f docker-compose.local.yml up -d
```

服务地址：

- Neo4j: `http://localhost:7474`
- Qdrant: `http://localhost:6333`

### 4. 安装依赖

```bash
npm run setup:all
```

### 5. 启动应用

```bash
npm run dev
```

访问：

- Frontend: `http://localhost:3000`
- Backend API: `http://localhost:5001`

## 方式二：Docker 本地构建部署

这种方式会从当前源码构建 `mirofish_zeplocal:local` 镜像，并同时启动应用、Neo4j 和 Qdrant，不会拉取原项目镜像。

```bash
cp .env.example .env
# 编辑 .env 后执行
docker compose up --build -d
```

访问：

- Frontend: `http://localhost:3000`
- Backend API: `http://localhost:5001`

停止服务：

```bash
docker compose down
```

## 常见问题

### 不要提交 `.env`

`.env` 是本机私有配置，包含 API Key、数据库密码等敏感信息。公开仓库只提交 `.env.example`。

### Zep Cloud 是否必须

默认不需要。`GRAPH_BACKEND=local` 时使用 Neo4j + Qdrant + LLM API。本项目保留 `GRAPH_BACKEND=zep` 兼容路径，但只有在显式切换为 `zep` 时才需要 `ZEP_API_KEY`。

### Docker Compose 与 GitHub Actions 的区别

`docker-compose.yml` 是用户在本机部署用的配置。

`.github/workflows/docker-image.yml` 是 GitHub Actions 自动构建镜像的 CI/CD 配置，只有推送 tag 或手动触发 workflow 时才会发布 GHCR 镜像。
