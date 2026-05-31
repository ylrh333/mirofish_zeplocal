"""
TemporalManager 使用示例

演示如何在 MiroFish 项目中集成和使用时间戳管理器。
"""

from app.services.temporal_manager import TemporalManager
from app.services.zep_graph_memory_updater import AgentActivity
from app.services.local_graph_store import LocalNeo4jGraphStore


# ==============================================
# 示例 1：基本初始化
# ===============================================

def example_basic_initialization():
    """基本初始化示例"""
    # 创建图谱存储实例
    graph_store = LocalNeo4jGraphStore()

    # 创建时间戳管理器
    temporal_manager = TemporalManager(
        graph_store=graph_store,
        api_key="your-api-key",  # 或从 Config 读取
        base_url="https://api.openai.com/v1",
     model="gpt-4o-mini"
    )

    print("TemporalManager 初始化完成")
    return temporal_manager

# =================================================
# 示例 2：处理单个智能体活动
# =======================================================

def example_process_single_activity():
    """处理单个活动示例"""
    graph_store = LocalNeo4jGraphStore()
    temporal_manager = TemporalManager(graph_store=graph_store)

    # 创建一个智能体活动（发帖反对政策）
    activity = AgentActivity(
        platform='twitter',
        agent_id=1,
        agent_name='张三',
        action_type='CREATE_POST',
        action_args={'content': '我反对这个新政策，它会损害我们的利益！'},
        round_num=10,
     timestamp='2024-01-15T10:30:00'
    )

    # 更新图谱
    temporal_manager.update_graph_with_activity(
        activity=activity,
        graph_id='my-graph-id',
        project_id='my-project-id'
    )

    print(f"已处理活动: {activity.agent_name} - {activity.action_type}")


# ================================
# 示例 3：集成到模拟运行流程
# ===================================================

def example_integrate_with_simulation():
    """集成到模拟运行流程"""
    from app.services.zep_graph_memory_updater import ZepGraphMemoryUpdater

    # 初始化组件
    graph_store = LocalNeo4jGraphStore()
    temporal_manager = TemporalManager(graph_store=graph_store)

  # 创建 Zep 图谱更新器（用于批量发送到 Zep）
    zep_updater = ZepGraphMemoryUpdater(graph_id='my-graph-id')
    zep_updater.start()

    # 模拟运行中的活动流
    activities = [
        AgentActivity(
            platform='twitter',
            agent_id=1,
       agent_name='张三',
            action_type='CREATE_POST',
            action_args={'content': '我支持这个政策'},
          round_num=1,
            timestamp='2024-01-15T10:00:00'
        ),
    AgentActivity(
            platform='twitter',
            agent_id=1,
       agent_name='张三',
            action_type='CREATE_POST',
            action_args={'content': '我现在反对这个政策了'},
            round_num=5,
          timestamp='2024-01-15T11:00:00'
        ),
  ]

    # 处理每个活动
    for activity in activities:
        # 1. 更新本地图谱的时间戳
        temporal_manager.update_graph_with_activity(
          activity=activity,
            graph_id='my-graph-id',
            project_id='my-project-id'
        )

        # 2. 发送到 Zep（用于图谱构建）
        zep_updater.add_activity(activity)

    # 停止 Zep 更新器
    zep_updater.stop()

    print("模拟运行完成")


# ========================================================
# 示例 4：批量处理活动日志
# =========================================================

def example_batch_process_from_log():
    """从日志文件批量处理活动"""
    import json

    graph_store = LocalNeo4jGraphStore()
    temporal_manager = TemporalManager(graph_store=graph_store)

    # 读取活动日志文件
    log_file = '/path/to/simulation/twitter/actions.jsonl'
    graph_id = 'my-graph-id'
    project_id = 'my-project-id'

    with open(log_file, 'r', encoding='utf-8') as f:
    for line in f:
            data = json.loads(line)

            # 跳过事件类型的条目
            if 'event_type' in data:
              continue

            # 创建活动对象
        activity = AgentActivity(
                platform='twitter',
                agent_id=data.get('agent_id', 0),
                agent_name=data.get('agent_name', ''),
                action_type=data.get('action_type', ''),
                action_args=data.get('action_args', {}),
                round_num=data.get('round', 0),
                timestamp=data.get('timestamp', '')
            )

          # 处理活动
     temporal_manager.update_graph_with_activity(
                activity=activity,
             graph_id=graph_id,
                project_id=project_id
        )

    print("批量处理完成")


# =================================================
# 示例 5：自定义冲突关系
# ========================================================

def example_custom_conflicting_relations():
    """自定义冲突关系映射"""
    graph_store = LocalNeo4jGraphStore()
    temporal_manager = TemporalManager(graph_store=graph_store)

    # 扩展冲突关系映射
    temporal_manager.CONFLICTING_RELATIONS.update({
        '合作': ['竞争', '对抗'],
        '竞争': ['合作', '联盟'],
        '联盟': ['竞争', '对抗'],
    })

    print("已添加自定义冲突关系")


# ====================================
# 示例 6：查询实体的时间线
# =======================================================

def example_query_entity_timeline():
    """查询实体的关系时间线"""
    graph_store = LocalNeo4jGraphStore()

    # 查询张三的所有关系（包括已过期的）
    # 注意：这需要在 LocalNeo4jGraphStore 中实现相应的查询方法
    entity_name = '张三'
    graph_id = 'my-graph-id'

  # 示例查询（伪代码）
    # edges = graph_store.get_entity_edges_with_timeline(
    #   entity_name=entity_name,
    #     graph_id=graph_id,
    #     include_expired=True
    # )

    # 按时间排序
    # edges.sort(key=lambda e: e.get('valid_at', 0))

    # 打印时间线
    # for edge in edges:
    #     status = '已过期' if edge.get('expired_at') else '有效'
    #     print(f"第{edge['valid_at']}轮: {edge['source_name']} {edge['relation_name']} {edge['target_name']} ({status})")

    print("时间线查询示例")

# =========================================
# 示例 7：错误处理
# =================================================

def example_error_handling():
    """错误处理示例"""
    graph_store = LocalNeo4jGraphStore()
    temporal_manager = TemporalManager(graph_store=graph_store)

    activity = AgentActivity(
        platform='twitter',
        agent_id=1,
        agent_name='张三',
        action_type='CREATE_POST',
        action_args={'content': '测试内容'},
        round_num=1,
        timestamp='2024-01-15T10:00:00'
    )

    try:
        temporal_manager.update_graph_with_activity(
            activity=activity,
            graph_id='my-graph-id',
        project_id='my-project-id'
        )
    except Exception as e:
        print(f"处理活动失败: {e}")
        # 记录错误日志
        # 可以选择跳过或重试


# =======================================================
# 示例 8：性能优化 - 批量更新
# ======================================================

def example_batch_update_optimization():
    """批量更新优化示例"""
    graph_store = LocalNeo4jGraphStore()
    temporal_manager = TemporalManager(graph_store=graph_store)

    # 收集需要更新的活动
    activities_buffer = []
    graph_id = 'my-graph-id'
    project_id = 'my-project-id'

    # 模拟接收活动
    for i in range(100):
        activity = AgentActivity(
            platform='twitter',
            agent_id=i % 10,
            agent_name=f'Agent_{i % 10}',
            action_type='CREATE_POST',
            action_args={'content': f'Post {i}'},
            round_num=i // 10,
            timestamp=f'2024-01-15T{10 + i // 60:02d}:{i % 60:02d}:00'
      )
        activities_buffer.append(activity)

        # 每 10 个活动批量处理一次
        if len(activities_buffer) >= 10:
            for act in activities_buffer:
                temporal_manager.update_graph_with_activity(
                activity=act,
             graph_id=graph_id,
                    project_id=project_id
                )
            activities_buffer.clear()
            print(f"已处理 {i + 1} 个活动")

    # 处理剩余的活动
    for act in activities_buffer:
        temporal_manager.update_graph_with_activity(
            activity=act,
            graph_id=graph_id,
          project_id=project_id
        )

    print("批量更新完成")


# ===========================================
# 主函数
# =========================================

if __name__ == '__main__':
    print("TemporalManager 使用示例\n")

    print("=" * 80)
    print("示例 1: 基本初始化")
    print("=" * 80)
    # example_basic_initialization()

    print("\n" + "=" * 80)
    print("示例 2: 处理单个活动")
    print("=" * 80)
    # example_process_single_activity()

    print("\n" + "=" * 80)
    print("示例 3: 集成到模拟运行")
    print("=" * 80)
    # example_integrate_with_simulation()

    print("\n" + "=" * 80)
    print("示例 4: 批量处理日志")
    print("=" * 80)
    # example_batch_process_from_log()

    print("\n" + "=" * 80)
    print("示例 5: 自定义冲突关系")
    print("=" * 80)
    example_custom_conflicting_relations()

    print("\n" + "=" * 80)
    print("示例 6: 查询实体时间线")
    print("=" * 80)
    example_query_entity_timeline()

    print("\n" + "=" * 80)
    print("示例 7: 错误处理")
    print("=" * 80)
    # example_error_handling()

    print("\n" + "=" * 80)
    print("示例 8: 批量更新优化")
    print("=" * 80)
    # example_batch_update_optimization()

    print("\n所有示例完成！")
