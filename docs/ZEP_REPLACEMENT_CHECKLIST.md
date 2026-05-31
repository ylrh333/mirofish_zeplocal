# Zep Cloud 本地化替换验证清单

本文档用于验证 MiroFish 从 Zep Cloud 切换到本地后端（Neo4j + Qdrant + Claude）后，所有功能是否正常工作。

## 📋 验证清单总览

| 步骤 | 功能模块 | Zep Cloud 功能 | 本地替代方案 | 验证状态 |
|------|---------|------------|-------------|-------|
| Step 1 | 图谱构建 | Zep NER + 关系抽取 | Claude API + Neo4j | ⬜ 待验证 |
| Step 2 | 模拟准备 | Zep 实体读取 + 上下文组装 | Neo4j 查询 + ContextAssembler | ⬜ 待验证 |
| Step 3 | 模拟运行 | Zep 时间戳管理 + 自动摘要 | TemporalManager + Claude API | ⬜ 待验证 |
| Step 4 | 报告生成 | Zep 语义搜索 + 结果格式化 | Qdrant 向量搜索 + ContextAssembler | ⬜ 待验证 |
| Step 5 | 交互对话 | Zep 节点查询 | Neo4j 查询 | ⬜ 待验证 |

---

## 🔍 详细验证项

### Step 1：图谱构建（Graph Build）

#### 功能1：创建图谱
- **Zep 功能**：`client.graph.create()`
- **本地实现**：`LocalNeo4jGraphStore.create_graph()`
- **验证方法**：
  ```bash
  # 启动 Neo4j
  docker-compose -f docker-compose.local.yml up -d
  
  # 设置环境变量
  export GRAPH_BACKEND=local
  
  # 上传测试文件，检查是否成功创建图谱
  ```
- **验证标准**：
  - ✅ 返回有效的 `graph_id`
  - ✅ Neo4j 中可以查询到对应的图谱节点
- **状态**：⬜ 待验证

#### 功能2：设置本体（Ontology）
- **Zep 功能**：`client.graph.set_ontology()`，定义实体类型和关系类型
- **本地实现**：`LocalNeo4jGraphStore.set_ontology()`
- **验证方法**：
  ```python
  ontology = {
    "entity_types": [
          {"name": "Person", "description": "人物"},
          {"name": "Organization", "description": "组织"}
      ],
      "edge_types": [
          {"name": "同事", "description": "同事关系"}
      ]
  }
  backend.set_ontology(graph_id, ontology)
  ```
- **验证标准**：
  - ✅ 本体信息存储在 Neo4j 中
  - ✅ 后续提取时只提取定义的类型
- **状态**：⬜ 待验证

#### 功能3：NER + 关系抽取
- **Zep 功能**：`client.graph.add_batch()`，自动提取实体和关系
- **本地实现**：`ClaudeExtractor.extract_entities_and_relations()`
- **验证方法**：
  ```python
  text = "张三是李四的同事，他们在2024年1月一起参与了项目A。"
  result = extractor.extract_entities_and_relations(text, ontology)
  ```
- **验证标准**：
  - ✅ 提取出实体：张三（Person）、李四（Person）、项目A（Project）
  - ✅ 提取出关系：张三-[同事]->李四
  - ✅ 只提取本体中定义的类型
- **状态**：⬜ 待验证

#### 功能4：时间戳字段
- **Zep 功能**：边自动带有 `valid_at`, `invalid_at`, `expired_at`
- **本地实现**：`LocalNeo4jGraphStore` 在边上添加时间戳字段
- **验证方法**：
  ```cypher
  MATCH ()-[r]->() RETURN r.valid_at, r.invalid_at, r.expired_at LIMIT 5
  ```
- **验证标准**：
  - ✅ 所有边都有 `valid_at` 字段
  - ✅ `invalid_at` 和 `expired_at` 初始为 null
- **状态**：⬜ 待验证

---

### Step 2：模拟准备（Simulation Preparation）

#### 功能5：实体读取
- **Zep 功能**：`ZepEntityReader.filter_defined_entities()`
- **本地实现**：`LocalEntityReader.filter_defined_entities()`
- **验证方法**：
  ```python
  entities = reader.filter_defined_entities(graph_id, entity_types=["Person"])
  ```
- **验证标准**：
  - ✅ 返回所有 Person 类型的实体
  - ✅ 每个实体包含 `uuid`, `name`, `type`, `summary`
- **状态**：⬜ 待验证

#### 功能6：上下文组装
- **Zep 功能**：自动把 JSON 格式的图谱数据翻译成自然语言
- **本地实现**：`ContextAssembler.assemble_entity_context()`
- **验证方法**：
  ```python
  entity = {"name": "张三", "type": "Person", "summary": "工程师"}
  edges = [{"source": "张三", "target": "李四", "type": "同事", "valid_at": "2024-01-01"}]
  context = assembler.assemble_entity_context(entity, edges)
  ```
- **验证标准**：
  - ✅ 返回自然语言描述："张三工程师。与李四是同事关系（2024-01-01 至今）。"
  - ✅ 自动过滤掉 `expired_at` 不为空的边
- **状态**：⬜ 待验证

---

### Step 3：模拟运行（Simulation Running）

#### 功能7：时间戳管理（最关键）
- **Zep 功能**：自动检测冲突信息，更新时间戳
- **本地实现**：`TemporalManager.update_graph_with_activity()`
- **验证方法**：
  ```python
  # 第1轮：张三支持政策
  activity1 = AgentActivity(
      agent_name="张三",
      action_type="CREATE_POST",
      action_args={"content": "我支持这个政策"},
      round_num=1
  )
  temporal_manager.update_graph_with_activity(activity1, graph_id, project_id)
  
  # 第10轮：张三反对政策
  activity2 = AgentActivity(
      agent_name="张三",
      action_type="CREATE_POST",
      action_args={"content": "我现在反对这个政策"},
      round_num=10
  )
  temporal_manager.update_graph_with_activity(activity2, graph_id, project_id)
  ```
- **验证标准**：
  - ✅ 第1轮的"支持"边被更新：`invalid_at=10`, `expired_at=10`
  - ✅ 插入新的"反对"边：`valid_at=10`
  - ✅ 张三的摘要自动更新："张三从支持转为反对"
- **状态**：⬜ 待验证

#### 功能8：自动摘要更新
- **Zep 功能**：当实体信息变化时，自动重新生成摘要
- **本地实现**：`TemporalManager._update_entity_summary()`，调用 Claude API
- **验证方法**：
  ```python
  # 查询张三的摘要
  entity = graph_store.get_node(graph_id, "张三")
  print(entity["summary"])
  ```
- **验证标准**：
  - ✅ 摘要反映最新状态："张三从支持转为反对"
  - ✅ 摘要简洁（1-2句话）
- **状态**：⬜ 待验证

---

### Step 4：报告生成（Report Generation）

#### 功能9：语义搜索
- **Zep 功能**：`client.graph.search()`，混合搜索（向量 + BM25）
- **本地实现**：`LocalToolsService.quick_search()`，Qdrant 向量搜索
- **验证方法**：
  ```python
  results = tools.quick_search(graph_id, query="张三和李四的关系", limit=10)
  ```
- **验证标准**：
  - ✅ 返回相关的事实列表
  - ✅ 结果按相关性排序
- **状态**：⬜ 待验证

#### 功能10：结果格式化
- **Zep 功能**：搜索结果自动格式化成自然语言
- **本地实现**：`ContextAssembler.assemble_search_results()`
- **验证方法**：
  ```python
  formatted = assembler.assemble_search_results(
      query="张三",
      facts=["张三是工程师", "张三与李四是同事"]
  )
  ```
- **验证标准**：
  - ✅ 返回格式化的文本，包含查询和结果列表
  - ✅ LLM 可以直接理解
- **状态**：⬜ 待验证

#### 功能11：过滤过期边
- **Zep 功能**：查询时自动过滤 `expired_at` 不为空的边
- **本地实现**：`LocalBackend.get_all_edges()` 自动过滤
- **验证方法**：
  ```python
  edges = backend.get_all_edges(graph_id)
  # 检查是否有 expired_at 不为空的边
  expired_edges = [e for e in edges if e.get("expired_at")]
  assert len(expired_edges) == 0
  ```
- **验证标准**：
  - ✅ 返回的边列表中没有过期边
  - ✅ 报告中不会出现过时信息
- **状态**：⬜ 待验证

---

### Step 5：交互对话（Interactive Chat）

#### 功能12：节点查询
- **Zep 功能**：`client.graph.node.get()`
- **本地实现**：`LocalNeo4jGraphStore.get_node()`
- **验证方法**：
  ```python
  entity = backend.get_node(graph_id, entity_uuid)
  ```
- **验证标准**：
  - ✅ 返回实体的完整信息
  - ✅ 包含 `name`, `type`, `summary`, `attributes`
- **状态**：⬜ 待验证

---

## 🔧 环境配置验证

### 配置项检查
```bash
# .env 文件必须包含以下配置
GRAPH_BACKEND=local

# Neo4j
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=mirofish_zeplocal

# Qdrant
QDRANT_URL=http://localhost:6333
QDRANT_COLLECTION_CHUNKS=mirofish_zeplocal_chunks

# Claude API
LLM_API_KEY=your_claude_api_key
LLM_BASE_URL=https://api.anthropic.com/v1
LLM_MODEL_NAME=claude-opus-4-7
```

### 服务启动检查
```bash
# 1. 启动 Neo4j + Qdrant
docker-compose -f docker-compose.local.yml up -d

# 2. 检查 Neo4j
curl http://localhost:7474

# 3. 检查 Qdrant
curl http://localhost:6333/collections
# 4. 启动 MiroFish 后端
npm run backend
```

---

## 📊 性能对比验证

### 成本对比
| 指标 | Zep Cloud | 本地方案 |
|------|-----------|---------|
| Step 1 文本处理 | 💰💰💰 容易超额 | ✅ 免费（Claude API） |
| Step 3 模拟更新 | 💰💰💰 高频调用 | ✅ 免费（本地存储） |
| Step 4 报告检索 | 💰💰 中频调用 | ✅ 免费（Qdrant） |
| **总成本** | **容易超免费额度** | **完全免费（仅 Claude API）** |

### 功能对比
| 功能 | Zep Cloud | 本地方案 | 状态 |
|------|-----------|---------|------|
| 时效性与自动摘要 | ✅ 原生支持 | ✅ TemporalManager 实现 | ⬜ 待验证 |
| 上下文自动组装 | ✅ 原生支持 | ✅ ContextAssembler 实现 | ⬜ 待验证 |
| 长文本摄入 | ✅ 支持多种格式 | ✅ Claude API 支持 | ⬜ 待验证 |
| 自定义本体约束 | ✅ 原生支持 | ✅ Neo4j Schema 实现 | ⬜ 待验证 |

---

## ✅ 验证通过标准

### 必须通过的测试
1. ✅ 完整跑通一次模拟流程（Step 1 → Step 5）
2. ✅ 时间戳管理正确（冲突检测 + 摘要更新）
3. ✅ 上下文组装输出自然语言
4. ✅ 报告生成无错误
5. ✅ 成本降低（Zep 费用为0）

### 可选优化项
- ⬜ 向量搜索性能优化
- ⬜ Neo4j 查询性能优化
- ⬜ Claude API 调用批量化

---

## 🐛 已知问题与解决方案

### 问题1：claude_extractor.py 缩进错误
- **状态**：✅ 已修复
- **解决方案**：手动替换为正确代码

### 问题2：Agent 2 被 429 中断
- **状态**：✅ 已手动补全
- **补全文件**：`context_assembler.py`, `graph_backend.py`

### 问题3：local_entity_reader.py 和 local_tools.py 未验证
- **状态**：⬜ 待验证
- **计划**：运行测试用例验证

---

## 📝 验证记录

### 验证日期：____年____月____日
### 验证人员：____________
### 验证环境：
- OS: ________________
- Python: ________________
- Neo4j: ________________
- Qdrant: ________________

### 验证结果：
- [ ] 全部通过
- [ ] 部分通过（详见问题记录）
- [ ] 未通过

### 问题记录：
1. ________________
2. _____________
3. ____________

---

## 🎉 验证完成后的下一步

1. ✅ 更新 README.md，添加本地化部署说明
2. ✅ 创建 Docker Compose 一键启动脚本
3. ✅ 编写性能测试脚本
4. ✅ 提交 Pull Request

---

**文档版本**：v1.0  
**最后更新**：2026-05-19  
**维护者**：MiroFish 本地化改造团队
