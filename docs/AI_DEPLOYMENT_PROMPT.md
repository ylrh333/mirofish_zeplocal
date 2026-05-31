# AI Deployment Prompt for mirofish_zeplocal

把下面这段内容复制给 Codex、Cursor、Claude Code 或其他本机 AI 编程代理，它就可以按步骤在你的电脑上部署 `mirofish_zeplocal`。

```text
你是我的本机部署助手。请帮我在当前电脑上部署 GitHub 项目 mirofish_zeplocal。

项目地址：
https://github.com/<your-github-name>/mirofish_zeplocal

部署目标：
1. 下载源码到本机。
2. 使用 .env.example 创建 .env。
3. 提醒我填写 LLM_API_KEY 和 EMBEDDING_API_KEY，不要把任何 API Key 打印到终端或写进日志。
4. 默认使用 GRAPH_BACKEND=local。
5. 启动 Neo4j 和 Qdrant。
6. 安装前端、后端依赖。
7. 启动应用。
8. 验证前端 http://localhost:3000 和后端 http://localhost:5001 可访问。

重要安全规则：
- 不要上传、提交、展示 .env。
- 不要把 API Key、Token、密码写入 README、代码、命令历史说明或 Git commit。
- 不要运行 git push。
- 不要修改 .github/workflows，除非我明确要求。
- 这个仓库默认不包含 GitHub Actions workflow，不影响本地部署。
- 如果需要安装全局依赖、删除文件、修改系统配置或发布镜像，先停下来问我。

推荐部署方式一：源码开发模式

步骤：
1. 检查本机是否安装：
   - Node.js >= 18
   - Python 3.11 或 3.12
   - uv
   - Docker
2. 克隆项目：
   git clone https://github.com/<your-github-name>/mirofish_zeplocal.git
   cd mirofish_zeplocal
3. 创建配置：
   cp .env.example .env
4. 让我填写 .env 里的：
   - LLM_API_KEY
   - LLM_BASE_URL
   - LLM_MODEL_NAME
   - EMBEDDING_API_KEY
   - EMBEDDING_BASE_URL
   - EMBEDDING_MODEL_NAME
   默认保留：
   - GRAPH_BACKEND=local
   - NEO4J_URI=bolt://localhost:7687
   - NEO4J_USER=neo4j
   - NEO4J_PASSWORD=mirofish_zeplocal
   - QDRANT_URL=http://localhost:6333
   - QDRANT_COLLECTION_CHUNKS=mirofish_zeplocal_chunks
5. 启动本地图谱服务：
   docker compose -f docker-compose.local.yml up -d
6. 安装依赖：
   npm run setup:all
7. 启动应用：
   npm run dev
8. 验证：
   - 打开 http://localhost:3000
   - 检查 http://localhost:5001
   - 检查 http://localhost:7474
   - 检查 http://localhost:6333/collections

推荐部署方式二：Docker 本地构建模式

步骤：
1. 克隆项目并进入目录。
2. cp .env.example .env
3. 让我填写 .env 里的 LLM 和 Embedding API 配置。
4. 执行：
   docker compose up --build -d
5. 验证：
   - http://localhost:3000
   - http://localhost:5001
   - http://localhost:7474
   - http://localhost:6333/collections

部署完成后，请输出：
1. 项目路径。
2. 前端地址。
3. 后端地址。
4. Neo4j 地址。
5. Qdrant 地址。
6. 本次没有提交或上传 .env 的确认。
7. 如果失败，列出失败命令、错误摘要和下一步建议。
```

## 维护者提示

公开仓库 README 里可以这样写：

```text
如果你不熟悉部署，可以把 docs/AI_DEPLOYMENT_PROMPT.md 的内容复制给本机 AI 编程助手，让它按说明自动检查环境、创建配置、启动服务并验证部署。部署过程中只需要你自己填写 API Key，AI 不应打印或上传这些密钥。
```
