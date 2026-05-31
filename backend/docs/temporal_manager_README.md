# TemporalManager - 时间戳管理器

## 概述

`TemporalManager` 是 MiroFish 本地化替换方案的核心模块，负责在模拟运行过程中管理图谱的时间戳，处理智能体的观点变化和关系冲突。

## 核心功能

### 1. 观点变化检测

通过调用 LLM 分析智能体的活动（发帖、点赞、评论等），提取其中表达的态度变化：

```python
activity = AgentActivity(
    agent_name='张三',
    action_type='CREATE_POST',
    action_args={'content': '我现在反对这个政策了'},
    round_num=10
)

# TemporalManager 会调用 LLM 分析：
# - 是否表达了明确态度？
# - 对什么实体的态度？
# - 新态度是什么？
```

### 2. 冲突检测

根据预定义的冲突关系映射，检测与新态度冲突的旧边：

```python
CONFLICTING_RELATIONS = {
    '支持': ['反对', '批评', '质疑'],
    '反对': ['支持', '赞同', '拥护'],
    '喜欢': ['讨厌', '厌恶'],
    # ...
}

# 如果张三新态度是"反对"，则查找：
# (张三)-[支持/赞同/拥护]->(目标实体) 的旧边
```

### 3. 时间戳更新

为冲突的旧边设置失效时间：

```python
# 旧边更新：
# - invalid_at = 当前轮次
# - expired_at = 当前轮次

# 新边插入：
# - valid_at = 当前轮次
# - invalid_at = None
# - expired_at = None
```

### 4. 摘要重新生成

调用 LLM 根据实体的最新关系重新生成摘要：

```python
# 输入：实体的所有有效边
# - 张三 同事 李四（第1轮 至 第5轮）
# - 张三 反对 新政策（第10轮 至今）

# 输出：
# "张三曾是李四的同事，目前对新政策持反对态度。"
```

## 架构设计

### 数据流

```
AgentActivity (智能体活动)
    ↓
TemporalManager.update_graph_with_activity()
    ↓
1. _extract_attitude_changes() → 调用 LLM 提取观点
    ↓
2. _process_attitude_change()
    ├─ _detect_conflicts() → 查找冲突边
    ├─ _update_edge_timestamps() → 更新旧边时间戳
    └─ _insert_new_edge() → 插入新边
    ↓
3. _update_entity_summary() → 调用 LLM 重新生成摘要
    ↓
图谱更新完成
```

### 与现有系统的集成

```
模拟运行 (SimulationRunner)
    ↓
生成活动 (AgentActivity)
    ↓
    ├─→ ZepGraphMemoryUpdater → 发送到 Zep Cloud（用于图谱构建）
    └─→ TemporalManager → 更新本地图谱时间戳
```
## 使用方法

### 基本用法

```python
from app.services.temporal_manager import TemporalManager
from app.services.local_graph_store import LocalNeo4jGraphStore

# 1. 初始化
graph_store = LocalNeo4jGraphStore()
temporal_manager = TemporalManager(graph_store=graph_store)

# 2. 处理活动
activity = AgentActivity(...)
temporal_manager.update_graph_with_activity(
    activity=activity,
    graph_id='my-graph-id',
    project_id='my-project-id'
)
```

### 集成到模拟流程

```python
# 在 SimulationRunner 中添加
from app.services.temporal_manager import TemporalManager

class SimulationRunner:
    def __init__(self, ...):
      # 现有初始化
        self.zep_updater = ZepGraphMemoryUpdater(graph_id)
        
        # 新增：时间戳管理器
        self.temporal_manager = TemporalManager(
            graph_store=self.graph_store
        )
    
    def _process_agent_action(self, agent, action):
        # 现有逻辑：记录活动
        activity = AgentActivity(...)
        
        # 发送到 Zep
        self.zep_updater.add_activity(activity)
        
        # 新增：更新本地图谱时间戳
        self.temporal_manager.update_graph_with_activity(
            activity=activity,
            graph_id=self.graph_id,
            project_id=self.project_id
     )
```

## 配置

### 环境变量

```bash
# .env 文件
LLM_API_KEY=your-api-key
LLM_BASE_URL=https://api.openai.com/v1
LLM_MODEL_NAME=gpt-4o-mini

# Neo4j 配置（用于本地图谱存储）
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=your-password
NEO4J_DATABASE=neo4j
```

### 自定义冲突关系

```python
temporal_manager = TemporalManager(graph_store=graph_store)

# 扩展冲突关系映射
temporal_manager.CONFLICTING_RELATIONS.update({
    '合作': ['竞争', '对抗'],
    '竞争': ['合作', '联盟'],
})
```

## 实现细节

### 1. LLM Prompt 设计

#### 观点提取 Prompt

```
请分析以下社交媒体活动，判断用户是否表达了对某个实体的态度变化。

活动信息：
- 用户：张三
- 动作类型：CREATE_POST
- 描述：张三: 发布了一条帖子：「我反对这个政策！」

请以 JSON 格式返回：
{
  "has_attitude": true/false,
    "changes": [
        {
            "target_entity": "实体名称",
            "new_attitude": "支持/反对/批评等",
            "confidence": 0.0-1.0,
            "evidence": "证据描述"
        }
    ]
}
```

#### 摘要生成 Prompt

```
请根据以下关系信息，生成实体「张三」的最新摘要（1-2句话）。

当前有效关系：
- 张三 同事 李四（第1轮 至 第5轮）
- 张三 反对 新政策（第10轮 至今）

要求：
1. 摘要要简洁，突出最重要的关系和特征
2. 如果有时间信息，优先描述最近的关系
3. 如果有冲突的关系，要体现变化
```

### 2. 数据库查询

#### 查找冲突边

```cypher
MATCH (a:Entity {name: $agent_name})-[r:REL]->(t:Entity {name: $target_entity})
WHERE r.graph_id = $graph_id 
  AND r.name IN $conflicting_types
  AND (r.invalid_at IS NULL OR r.invalid_at > $current_round)
RETURN r.uuid
```

#### 更新边时间戳

```cypher
MATCH ()-[r:REL {uuid: $edge_uuid, graph_id: $graph_id}]->()
SET r.invalid_at = $round_num, 
    r.expired_at = $round_num
```

#### 插入新边

```cypher
MATCH (s:Entity {name: $source_name, graph_id: $graph_id})
MATCH (t:Entity {name: $target_name, graph_id: $graph_id})
CREATE (s)-[r:REL {
    uuid: $uuid,
    graph_id: $graph_id,
    name: $relation_name,
    fact: $fact,
    valid_at: $round_num,
    invalid_at: NULL,
    expired_at: NULL,
    created_at: $timestamp
}]->(t)
```

### 3. 错误处理

```python
def update_graph_with_activity(self, activity, graph_id, project_id):
    try:
        # 1. 提取观点变化
        attitude_changes = self._extract_attitude_changes(activity)
        
        # 2. 处理每个变化
      for change in attitude_changes:
            try:
                self._process_attitude_change(change, graph_id, project_id)
            except Exception as e:
                logger.error(f"处理观点变化失败: {change}, error={e}")
                # 继续处理其他变化
        
        # 3. 更新摘要
        for entity_name in affected_entities:
            try:
                self._update_entity_summary(entity_name, graph_id, project_id)
            except Exception as e:
                logger.error(f"更新摘要失败: {entity_name}, error={e}")
                # 继续处理其他实体
    
    except Exception as e:
        logger.error(f"处理活动失败: {activity}, error={e}")
```

## 性能优化

### 1. 批量处理

```python
# 收集活动，批量处理
activities_buffer = []

for activity in activity_stream:
    activities_buffer.append(activity)
    
    if len(activities_buffer) >= 10:
        for act in activities_buffer:
            temporal_manager.update_graph_with_activity(act, ...)
        activities_buffer.clear()
```

### 2. 异步处理

```python
import asyncio

async def process_activity_async(activity):
    # 异步调用 LLM
    attitude_changes = await temporal_manager._extract_attitude_changes_async(activity)
    # ...

# 并发处理多个活动
await asyncio.gather(*[process_activity_async(act) for act in activities])
```

### 3. 缓存优化

```python
from functools import lru_cache

class TemporalManager:
    @lru_cache(maxsize=1000)
    def _get_entity_edges(self, entity_name, graph_id, project_id):
        # 缓存实体的边查询结果
        pass
```

## 测试

### 运行测试

```bash
cd backend
pytest tests/test_temporal_manager.py -v
```

### 测试覆盖

- ✅ 观点提取 Prompt 构建
- ✅ LLM 响应解析（有效/无效/低置信度）
- ✅ 冲突关系映射
- ✅ 边格式化
- ✅ 完整更新流程
- ✅ 集成场景测试

## 未来改进

### 1. 完善图谱存储接口

当前 `_detect_conflicts()`, `_update_edge_timestamps()` 等方法需要根据实际的图谱存储接口实现。

建议在 `LocalNeo4jGraphStore` 中添加：

```python
class LocalNeo4jGraphStore:
    def find_conflicting_edges(self, agent_name, target_entity, conflicting_types, graph_id):
        """查找冲突边"""
        pass
    
    def update_edge_timestamps(self, edge_uuid, round_num, graph_id):
    """更新边时间戳"""
        pass
    
    def insert_edge(self, edge_data):
        """插入新边"""
        pass
    
    def get_entity_edges(self, entity_name, graph_id, include_expired=False):
        """获取实体的边"""
        pass
```

### 2. 支持更多活动类型

当前主要处理发帖、点赞、评论等。可以扩展支持：

- 关注/取消关注
- 加入/退出群组
- 修改个人资料
- 删除帖子

### 3. 增强冲突检测

- 支持多跳关系冲突（朋友的敌人）
- 支持时间衰减（旧关系权重降低）
- 支持关系强度（强支持 vs 弱支持）

### 4. 优化 LLM 调用

- 批量提取观点（一次调用处理多个活动）
- 使用更小的模型（如 gpt-3.5-turbo）
- 本地缓存常见模式

## 常见问题

### Q1: 如何处理 LLM 调用失败？

A: TemporalManager 会捕获异常并记录日志，不会中断整个流程。可以配置重试机制：

```python
from tenacity import retry, stop_after_attempt, wait_exponential

@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
def _extract_attitude_changes(self, activity):
    # LLM 调用逻辑
    pass
```

### Q2: 如何验证时间戳更新是否正确？

A: 可以查询图谱中的边，检查时间戳字段：

```python
# 查询张三的所有边（包括已过期的）
edges = graph_store.get_entity_edges(
    entity_name='张三',
    graph_id='my-graph-id',
    include_expired=True
)

for edge in edges:
    print(f"{edge['name']}: valid_at={edge['valid_at']}, invalid_at={edge['invalid_at']}")
```

### Q3: 如何处理模糊的态度变化？

A: 通过置信度阈值过滤：

```python
# 在 _parse_attitude_changes 中
if change_data.get('confidence', 0) < 0.6:
    continue  # 跳过低置信度的变化
```

可以根据实际情况调整阈值。

## 许可证

本仓库整体遵循 AGPL-3.0。
