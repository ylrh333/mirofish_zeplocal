"""
TemporalManager 测试用例

测试时间戳管理器的核心功能：
1. 观点变化提取
2. 冲突检测
3. 时间戳更新
4. 摘要生成
"""

import os
import sys
from datetime import datetime
from unittest.mock import Mock, patch

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.services.temporal_manager import AttitudeChange, TemporalManager
from app.services.zep_graph_memory_updater import AgentActivity


@pytest.fixture
def mock_graph_store():
    """模拟图谱存储"""
    return Mock()


@pytest.fixture
def mock_llm_client():
    """模拟 LLM 客户端"""
    return Mock()


@pytest.fixture
def temporal_manager(mock_graph_store, mock_llm_client):
    """创建 TemporalManager 实例"""
    manager = TemporalManager(
        graph_store=mock_graph_store,
        api_key="test-key",
        base_url="http://test",
        model="test-model",
    )
    manager.llm_client = mock_llm_client
    return manager


class TestTemporalManager:
    """TemporalManager 测试类"""

    def test_conflicting_relations_mapping(self, temporal_manager):
        """测试冲突关系映射"""
        assert "反对" in temporal_manager.CONFLICTING_RELATIONS["支持"]
        assert "支持" in temporal_manager.CONFLICTING_RELATIONS["反对"]
        assert "讨厌" in temporal_manager.CONFLICTING_RELATIONS["喜欢"]
        assert "喜欢" in temporal_manager.CONFLICTING_RELATIONS["讨厌"]

    def test_build_attitude_extraction_prompt(self, temporal_manager):
        """测试观点提取 Prompt 构建"""
        activity = AgentActivity(
            platform="twitter",
            agent_id=1,
            agent_name="张三",
            action_type="CREATE_POST",
            action_args={"content": "我反对这个政策！"},
            round_num=5,
            timestamp=datetime.now().isoformat(),
        )

        prompt = temporal_manager._build_attitude_extraction_prompt(activity)

        assert "张三" in prompt
        assert "CREATE_POST" in prompt
        assert "第5轮" in prompt or "轮次：5" in prompt
        assert "JSON" in prompt

    def test_parse_attitude_changes_valid_response(self, temporal_manager):
        """测试解析有效的 LLM 响应"""
        activity = AgentActivity(
            platform="twitter",
            agent_id=1,
            agent_name="张三",
            action_type="CREATE_POST",
            action_args={"content": "我反对这个政策！"},
            round_num=5,
            timestamp=datetime.now().isoformat(),
        )

        llm_response = """
{
    "has_attitude": true,
    "changes": [
        {
            "target_entity": "新政策",
            "new_attitude": "反对",
            "confidence": 0.9,
            "evidence": "张三发帖明确表示反对"
        }
    ]
}
"""

        changes = temporal_manager._parse_attitude_changes(llm_response, activity)

        assert len(changes) == 1
        assert changes[0].agent_name == "张三"
        assert changes[0].target_entity == "新政策"
        assert changes[0].new_attitude == "反对"
        assert changes[0].round_num == 5

    def test_parse_attitude_changes_no_attitude(self, temporal_manager):
        """测试解析无态度变化的响应"""
        activity = AgentActivity(
            platform="twitter",
            agent_id=1,
            agent_name="张三",
            action_type="SEARCH_POSTS",
            action_args={"query": "天气"},
            round_num=5,
            timestamp=datetime.now().isoformat(),
        )

        llm_response = """
{
    "has_attitude": false,
    "changes": []
}
"""

        changes = temporal_manager._parse_attitude_changes(llm_response, activity)

        assert len(changes) == 0

    def test_parse_attitude_changes_low_confidence(self, temporal_manager):
        """测试过滤低置信度的变化"""
        activity = AgentActivity(
            platform="twitter",
            agent_id=1,
            agent_name="张三",
            action_type="LIKE_POST",
            action_args={},
            round_num=5,
            timestamp=datetime.now().isoformat(),
        )

        llm_response = """
{
    "has_attitude": true,
    "changes": [
        {
            "target_entity": "某政策",
            "new_attitude": "支持",
            "confidence": 0.3,
            "evidence": "点赞行为不明确"
        }
    ]
}
"""

        changes = temporal_manager._parse_attitude_changes(llm_response, activity)

        assert len(changes) == 0

    def test_format_edges_for_summary(self, temporal_manager):
        """测试边格式化"""
        edges = [
            {
                "source_name": "张三",
                "target_name": "李四",
                "relation_name": "同事",
                "valid_at": 1,
                "invalid_at": 5,
            },
            {
                "source_name": "张三",
                "target_name": "新政策",
                "relation_name": "反对",
                "valid_at": 10,
                "invalid_at": None,
            },
        ]

        formatted = temporal_manager._format_edges_for_summary(edges)

        assert "张三 同事 李四" in formatted
        assert "第1轮 至 第5轮" in formatted
        assert "张三 反对 新政策" in formatted
        assert "第10轮 至今" in formatted

    @patch("app.services.temporal_manager.TemporalManager._extract_attitude_changes")
    @patch("app.services.temporal_manager.TemporalManager._process_attitude_change")
    @patch("app.services.temporal_manager.TemporalManager._update_entity_summary")
    def test_update_graph_with_activity_full_flow(
        self,
        mock_update_summary,
        mock_process_change,
        mock_extract_changes,
        temporal_manager,
    ):
        """测试完整的图谱更新流程"""
        activity = AgentActivity(
            platform="twitter",
            agent_id=1,
            agent_name="张三",
            action_type="CREATE_POST",
            action_args={"content": "我现在支持这个政策了"},
            round_num=10,
            timestamp=datetime.now().isoformat(),
        )

        change = AttitudeChange(
            agent_name="张三",
            target_entity="新政策",
            old_attitude="反对",
            new_attitude="支持",
            round_num=10,
            evidence="张三发帖表示支持",
        )

        mock_extract_changes.return_value = [change]

        temporal_manager.update_graph_with_activity(
            activity=activity,
            graph_id="test-graph",
            project_id="test-project",
        )

        mock_extract_changes.assert_called_once_with(activity)
        mock_process_change.assert_called_once_with(change, "test-graph", "test-project")

        assert mock_update_summary.call_count == 2
        called_entities = [call[0][0] for call in mock_update_summary.call_args_list]
        assert "张三" in called_entities
        assert "新政策" in called_entities

    def test_detect_conflicts_returns_conflicting_types(self, temporal_manager):
        """测试冲突检测返回正确的冲突类型"""
        change = AttitudeChange(
            agent_name="张三",
            target_entity="新政策",
            old_attitude="",
            new_attitude="支持",
            round_num=10,
            evidence="测试",
        )

        conflicting_types = temporal_manager.CONFLICTING_RELATIONS.get(change.new_attitude, [])

        assert "反对" in conflicting_types
        assert "批评" in conflicting_types
        assert "质疑" in conflicting_types


class TestAttitudeChange:
    """AttitudeChange 数据类测试"""

    def test_attitude_change_creation(self):
        """测试创建观点变化记录"""
        change = AttitudeChange(
            agent_name="张三",
            target_entity="新政策",
            old_attitude="反对",
            new_attitude="支持",
            round_num=10,
            evidence="张三发帖表示支持",
        )

        assert change.agent_name == "张三"
        assert change.target_entity == "新政策"
        assert change.old_attitude == "反对"
        assert change.new_attitude == "支持"
        assert change.round_num == 10
        assert "支持" in change.evidence


class TestIntegrationScenarios:
    """集成场景测试"""

    @pytest.fixture
    def temporal_manager_with_real_llm(self, mock_graph_store):
        """创建带真实 LLM 配置的管理器（但不实际调用）"""
        return TemporalManager(
            graph_store=mock_graph_store,
            api_key="test-key",
            base_url="http://test",
            model="test-model",
        )

    def test_scenario_support_to_oppose(self, temporal_manager_with_real_llm):
        """场景测试：从支持变为反对"""
        activity = AgentActivity(
            platform="twitter",
            agent_id=1,
            agent_name="张三",
            action_type="CREATE_POST",
            action_args={"content": "我现在反对这个政策，它损害了我们的利益！"},
            round_num=15,
            timestamp=datetime.now().isoformat(),
        )

        mock_response = Mock()
        mock_response.choices = [Mock()]
        mock_response.choices[0].message.content = """
{
    "has_attitude": true,
    "changes": [
        {
            "target_entity": "新政策",
            "new_attitude": "反对",
            "confidence": 0.95,
            "evidence": "张三明确表示反对，并说明了理由"
        }
    ]
}
"""
        temporal_manager_with_real_llm.llm_client.chat.completions.create = Mock(return_value=mock_response)

        changes = temporal_manager_with_real_llm._extract_attitude_changes(activity)

        assert len(changes) == 1
        assert changes[0].new_attitude == "反对"
        assert changes[0].target_entity == "新政策"

    def test_scenario_like_post_with_content(self, temporal_manager_with_real_llm):
        """场景测试：点赞包含观点的帖子"""
        activity = AgentActivity(
            platform="twitter",
            agent_id=2,
            agent_name="李四",
            action_type="LIKE_POST",
            action_args={
                "post_content": "这个政策太棒了，我完全支持！",
                "post_author_name": "王五",
            },
            round_num=20,
            timestamp=datetime.now().isoformat(),
        )

        mock_response = Mock()
        mock_response.choices = [Mock()]
        mock_response.choices[0].message.content = """
{
    "has_attitude": true,
    "changes": [
        {
            "target_entity": "这个政策",
            "new_attitude": "支持",
            "confidence": 0.75,
            "evidence": "李四点赞了支持政策的帖子"
        }
    ]
}
"""
        temporal_manager_with_real_llm.llm_client.chat.completions.create = Mock(return_value=mock_response)

        changes = temporal_manager_with_real_llm._extract_attitude_changes(activity)

        assert len(changes) == 1
        assert changes[0].new_attitude == "支持"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
