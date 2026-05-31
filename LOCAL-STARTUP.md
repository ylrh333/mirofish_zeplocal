# MiroFish 本地启动指南

**版本：** 本地图谱后端版本（Neo4j + Qdrant + LLM API）

---

## 📋 快速开始（3步启动）

### 第1步：启动基础设施（Docker 容器）

```bash
cd MiroFish

# 启动 Neo4j 和 Qdrant
docker-compose -f docker-compose.local.yml up -d

# 验证容器启动
docker ps
```

**预期输出：**
```
✔ Network mirofish_zeplocal_default      Created
✔ Volume mirofish_zeplocal_qdrant_data   Created
✔ Volume mirofish_zeplocal_neo4j_data    Created
✔ Container mirofish_zeplocal_neo4j      Started
✔ Container mirofish_zeplocal_qdrant     Started
```

**服务地址：**
- Neo4j: http://localhost:7474 (用户名: neo4j, 密码: mirofish_zeplocal)
- Qdrant: http://localhost:6333

---

### 第2步：启动后端服务

```bash
cd MiroFish

npm run backend
```

**预期输出：**
```
 * Running on http://127.0.0.1:5001
 * Debug mode: on
 * Debugger is active!
```

**后端 API：** http://localhost:5001

---

### 第3步：启动前端应用

**在新终端中运行：**

```bash
cd MiroFish/frontend

npm run dev
```

**预期输出：**
```
VITE v7.2.7  ready in 580 ms
➜  Local:   http://localhost:3000/
```

**前端地址：** http://localhost:3000

---

## 🎯 完整启动清单

| 步骤 | 命令 | 地址 | 备注 |
|------|------|------|------|
| **1. Docker** | `docker-compose -f docker-compose.local.yml up -d` | - | 启动 Neo4j + Qdrant |
| **2. 后端** | `npm run backend` | http://localhost:5001 | Flask 服务 |
| **3. 前端** | `npm run dev` | http://localhost:3000 | Vite 开发服务器 |

---

## 📦 配置说明

### .env 文件

位置：项目根目录 `.env`

**关键配置：**
```env
# LLM API 配置
LLM_API_KEY=replace_with_your_llm_api_key
LLM_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
LLM_MODEL_NAME=qwen-plus

# 图谱后端（本地化）
GRAPH_BACKEND=local

# Neo4j 配置
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=mirofish_zeplocal

# Qdrant 配置
QDRANT_URL=http://localhost:6333
QDRANT_COLLECTION_CHUNKS=mirofish_zeplocal_chunks

# Flask 配置
FLASK_HOST=0.0.0.0
FLASK_PORT=5001
FLASK_DEBUG=True
```

---

## 🔍 验证服务状态

### 1. 检查 Docker 容器

```bash
docker ps --filter "name=mirofish"
```

### 2. 检查 Neo4j

```bash
curl http://localhost:7474
```

### 3. 检查 Qdrant

```bash
curl http://localhost:6333/collections
```

### 4. 检查后端 API

```bash
curl http://localhost:5001/api/graph
```

---

## 🚀 使用流程

### 1. 登录/进入主页
访问 http://localhost:3000

### 2. 上传文档
点击"上传文件"，支持以下格式：
- `.txt` - 纯文本
- `.md` - Markdown
- `.pdf` - PDF 文档

### 3. 设置本体（Ontology）
定义实体类型和关系类型，例如：
- 实体：Person, Organization, Product, Location
- 关系：colleague, owns, located_in, etc.

### 4. 构建图谱
点击"构建图谱"，系统将：
1. 使用 Claude API 进行 NER（命名实体识别）
2. 提取实体和关系
3. 存储到 Neo4j 图数据库

### 5. 准备模拟
系统自动从图谱中读取实体和关系

### 6. 运行模拟
根据配置运行 OASIS 社交媒体模拟

### 7. 生成报告
基于模拟结果生成分析报告

---

## 🛠️ 常见问题

### Q1：后端无法连接到 Neo4j
**检查项：**
```bash
# 1. Neo4j 是否启动
docker ps | grep neo4j

# 2. 检查 Neo4j 连接
curl bolt://localhost:7687

# 3. 查看 Neo4j 日志
docker logs mirofish_zeplocal_neo4j
```

### Q2：Claude API 报错
**检查项：**
- `.env` 文件中的 `ANTHROPIC_AUTH_TOKEN` 是否正确
- `ANTHROPIC_BASE_URL` 是否可访问
- 网络连接是否正常

### Q3：前端无法访问后端 API
**检查项：**
```bash
# 确保后端服务运行
curl http://localhost:5001/api/health

# 检查 CORS 配置（应该自动配置）
# 后端的 flask-cors 已开启
```

### Q4：Qdrant 无法连接
**检查项：**
```bash
# Qdrant 是否启动
docker ps | grep qdrant

# 检查 Qdrant API
curl http://localhost:6333/health
```

---

## 📂 项目结构

```
MiroFish/
├── backend/                          # Flask 后端
│   ├── app/
│   │   ├── api/
│   │   │   ├── graph.py             # 图谱构建路由
│   │   │   ├── simulation.py        # 模拟运行路由
│   │   │   └── report.py            # 报告生成路由
│   │   └── services/
│   │       ├── claude_extractor.py  # Claude NER 提取器
│   │       ├── local_graph_store.py # Neo4j 存储
│   │       ├── local_vector_store.py # Qdrant 向量
│   │       ├── temporal_manager.py  # 时间戳管理
│   │       └── ...                  # 其他服务
│   ├── run.py                        # 入口
│   └── requirements.txt              # 依赖
│
├── frontend/                         # Vue 前端
│   ├── src/
│   │   ├── api/                     # API 调用
│   │   ├── components/              # Vue 组件
│   │   └── ...
│   ├── package.json
│   └── vite.config.js
│
├── docker-compose.local.yml         # Docker Compose 配置
├── .env                             # 环境变量（本地化）
└── LOCAL-STARTUP.md                 # 本文档
```

---

## 🔧 依赖版本

### 后端依赖
- Python: >= 3.11
- Flask: >= 3.0.0
- Neo4j: >= 5.0.0
- Qdrant Client: >= 1.8.0
- Anthropic: >= 0.25.0
- OpenAI: >= 1.0.0

### 前端依赖
- Node.js: >= 16
- Vue: 3.x
- Vite: 7.x

### Docker 镜像
- Neo4j: 5.26
- Qdrant: v1.12.1

---

## 📊 系统架构

```
┌────────────────────────────────────┐
│      浏览器 (localhost:3000)        │
└────────────┬───────────────────────┘
             │ HTTP/JSON
┌────────────▼───────────────────────┐
│      Vue 前端 (Vite)                │
├────────────────────────────────────┤
│  components/views/store/i18n        │
└────────────┬───────────────────────┘
             │ HTTP API
┌────────────▼───────────────────────┐
│    Flask 后端 (localhost:5001)      │
├────────────────────────────────────┤
│  Routes:                            │
│  ├─ /api/graph/*                    │
│  ├─ /api/simulation/*               │
│  └─ /api/report/*                   │
└────────────┬───────────────────────┘
             │
   ┌─────────┼──────────┐
   │         │          │
   ▼         ▼          ▼
Neo4j    Qdrant    Claude API
  DB      Vector     (远程)
```

---

## 💾 数据存储

### Neo4j（图数据库）
- **存储位置：** Docker Volume `mirofish_neo4j_data`
- **数据内容：** 实体节点、关系边、时间戳信息
- **访问地址：** http://localhost:7474
- **凭证：** 用户名 `neo4j`，密码 `mirofish_zeplocal`

### Qdrant（向量数据库）
- **存储位置：** Docker Volume `mirofish_qdrant_data`
- **数据内容：** 文本向量、检索索引
- **访问地址：** http://localhost:6333
- **Collection：** `mirofish_zeplocal_chunks`

---

## 🌍 本地化说明

MiroFish 已 **100% 本地化**，不依赖 Zep Cloud：

| 功能 | 原方案 | 本地方案 | 成本 |
|------|--------|---------|------|
| NER 提取 | Zep Cloud | Claude API | 按 token 计费 |
| 图谱存储 | Zep Cloud | Neo4j | 免费 |
| 向量检索 | Zep Cloud | Qdrant | 免费 |
| 时间戳管理 | Zep Cloud | TemporalManager | 免费 |

---

## 🔐 安全建议

1. **生产环境**：修改 Neo4j 默认密码
   ```bash
   docker exec mirofish_zeplocal_neo4j neo4j-admin set-password newpassword
   ```

2. **API 密钥**：不要提交 `.env`，公开文档只保留占位值
   ```bash
   export LLM_API_KEY=replace_with_your_llm_api_key
   ```

3. **CORS 配置**：生产环境应限制跨域来源

---

## 📞 故障排查

### 后端启动失败

**症状：** `ModuleNotFoundError`

**解决方案：**
```bash
cd backend
uv sync --upgrade
uv run python run.py
```

### 前端编译失败

**症状：** `vite: command not found`

**解决方案：**
```bash
cd frontend
npm install
npm run dev
```

### Docker 容器启动失败

**症状：** `Error response from daemon`

**解决方案：**
```bash
# 清理旧容器
docker-compose -f docker-compose.local.yml down -v

# 重新启动
docker-compose -f docker-compose.local.yml up -d
```

---

## 📚 相关文档

- [backend/docs/temporal_manager_README.md](./backend/docs/temporal_manager_README.md) - 时间戳管理器
- [docs/ZEP_REPLACEMENT_CHECKLIST.md](./docs/ZEP_REPLACEMENT_CHECKLIST.md) - 验证清单
- [README.md](./README.md) - 项目概述
- [README-ZH.md](./README-ZH.md) - 中文说明

---

## ✨ 快捷命令

### 一键启动所有服务

```bash
#!/bin/bash
# 创建 start-all.sh

cd MiroFish

# 启动 Docker
echo "启动 Docker 服务..."
docker-compose -f docker-compose.local.yml up -d

# 等待服务就绪
echo "等待服务启动..."
sleep 5

# 启动后端
echo "启动后端..."
npm run backend &

# 等待后端启动
sleep 5

# 启动前端
echo "启动前端..."
cd frontend && npm run dev
```

### 一键关闭所有服务

```bash
#!/bin/bash
# 创建 stop-all.sh

# 关闭前端和后端进程
pkill -f "npm run"
pkill -f "python run.py"

# 关闭 Docker
docker-compose -f docker-compose.local.yml down

echo "所有服务已关闭"
```

---

## 🎓 学习资源

- **Neo4j 官方文档：** https://neo4j.com/docs/
- **Qdrant 官方文档：** https://qdrant.tech/documentation/
- **Claude API 文档：** https://docs.anthropic.com/
- **OASIS 文档：** https://github.com/camel-ai/camel

---

**祝你使用 MiroFish 愉快！** 🚀

如有问题，请查看本文档的 **📞 故障排查** 部分，或联系开发团队。
