"""
时间戳管理器 (Temporal Manager)

本地后端使用：分析模拟中的 Agent 活动，必要时更新本地图谱的时序关系。
"""

import json
import uuid
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Dict, List, Optional, TYPE_CHECKING

from openai import OpenAI

from ..config import Config
from ..utils.logger import get_logger

if TYPE_CHECKING:
    from .zep_graph_memory_updater import AgentActivity
else:
    AgentActivity = Any

logger = get_logger("mirofish.temporal_manager")


@dataclass
class AttitudeChange:
    """观点变化记录"""

    agent_name: str
    target_entity: str
    old_attitude: str
    new_attitude: str
    round_num: int
    evidence: str


class TemporalManager:
    """本地图谱时序关系管理器。"""

    CONFLICTING_RELATIONS = {
        "支持": ["反对", "批评", "质疑"],
        "反对": ["支持", "赞同", "拥护"],
        "批评": ["支持", "赞同", "拥护"],
        "赞同": ["反对", "批评", "质疑"],
        "拥护": ["反对", "批评", "质疑"],
        "质疑": ["支持", "赞同", "拥护"],
        "喜欢": ["讨厌", "厌恶"],
        "讨厌": ["喜欢", "喜爱"],
        "厌恶": ["喜欢", "喜爱"],
        "信任": ["不信任", "怀疑"],
        "不信任": ["信任"],
        "怀疑": ["信任"],
    }

    def __init__(
        self,
        graph_store,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        model: Optional[str] = None,
    ):
        self.graph_store = graph_store
        self.llm_client = OpenAI(
            api_key=api_key or Config.LLM_API_KEY,
            base_url=base_url or Config.LLM_BASE_URL,
        )
        self.model = model or Config.LLM_MODEL_NAME
        logger.info(f"TemporalManager 初始化完成: model={self.model}")

    def update_graph_with_activity(self, activity: AgentActivity, graph_id: str, project_id: str):
        """根据智能体活动更新图谱。"""
        try:
            attitude_changes = self._extract_attitude_changes(activity)
            if not attitude_changes:
                logger.debug(f"活动无观点变化: {activity.agent_name} - {activity.action_type}")
                return

            for change in attitude_changes:
                self._process_attitude_change(change, graph_id, project_id)

            affected_entities = {activity.agent_name}
            affected_entities.update(c.target_entity for c in attitude_changes)
            for entity_name in affected_entities:
                self._update_entity_summary(entity_name, graph_id, project_id)

            logger.info(
                f"成功处理活动: {activity.agent_name} - {activity.action_type}, "
                f"观点变化数: {len(attitude_changes)}"
            )
        except Exception as e:
            logger.error(f"处理活动失败: {activity.agent_name} - {activity.action_type}, error={e}")

    def _extract_attitude_changes(self, activity: AgentActivity) -> List[AttitudeChange]:
        prompt = self._build_attitude_extraction_prompt(activity)
        try:
            response = self.llm_client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "你是一个专业的社交网络分析助手，擅长从用户行为中提取观点变化。",
                    },
                    {"role": "user", "content": prompt},
                ],
                temperature=0.3,
                max_tokens=500,
            )
            result_text = response.choices[0].message.content.strip()
            return self._parse_attitude_changes(result_text, activity)
        except Exception as e:
            logger.error(f"LLM 提取观点变化失败: {e}")
            return []

    def _build_attitude_extraction_prompt(self, activity: AgentActivity) -> str:
        action_desc = activity.to_episode_text()
        return f"""
请分析以下社交媒体活动，判断用户是否表达了对某个实体（人物、政策、事件等）的态度变化。

活动信息：
- 用户：{activity.agent_name}
- 动作类型：{activity.action_type}
- 轮次：{activity.round_num}
- 描述：{action_desc}

请以 JSON 格式返回：
{{
  "has_attitude": true,
  "changes": [
    {{
      "target_entity": "实体名称",
      "new_attitude": "支持/反对/批评/赞同/质疑/喜欢/讨厌等",
      "confidence": 0.0,
      "evidence": "证据描述"
    }}
  ]
}}

只有明确表达态度的活动才返回 has_attitude=true；无法确定时返回 has_attitude=false。
"""

    def _parse_attitude_changes(self, llm_response: str, activity: AgentActivity) -> List[AttitudeChange]:
        try:
            json_start = llm_response.find("{")
            json_end = llm_response.rfind("}") + 1
            payload = llm_response[json_start:json_end] if json_start >= 0 and json_end > json_start else llm_response
            data = json.loads(payload)

            if not data.get("has_attitude", False):
                return []

            changes = []
            for change_data in data.get("changes", []):
                if change_data.get("confidence", 0) < 0.6:
                    continue
                changes.append(
                    AttitudeChange(
                        agent_name=activity.agent_name,
                        target_entity=change_data["target_entity"],
                        old_attitude="",
                        new_attitude=change_data["new_attitude"],
                        round_num=activity.round_num,
                        evidence=change_data.get("evidence", activity.to_episode_text()),
                    )
                )
            return changes
        except Exception as e:
            logger.error(f"解析 LLM 响应失败: {e}, response={llm_response[:200]}")
            return []

    def _process_attitude_change(self, change: AttitudeChange, graph_id: str, project_id: str):
        conflicting_edges = self._detect_conflicts(change, graph_id, project_id)
        for edge_uuid in conflicting_edges:
            self._update_edge_timestamps(edge_uuid, change.round_num, graph_id)
        self._insert_new_edge(change, graph_id, project_id)
        logger.info(
            f"处理观点变化: {change.agent_name} -> {change.target_entity}, "
            f"新态度={change.new_attitude}, 冲突边数={len(conflicting_edges)}"
        )

    def _detect_conflicts(self, change: AttitudeChange, graph_id: str, project_id: str) -> List[str]:
        conflicting_types = self.CONFLICTING_RELATIONS.get(change.new_attitude, [])
        if not conflicting_types:
            return []
        logger.debug(
            f"检测冲突: {change.agent_name} -> {change.target_entity}, 冲突类型={conflicting_types}"
        )
        return []

    def _update_edge_timestamps(self, edge_uuid: str, round_num: int, graph_id: str):
        logger.debug(f"更新边时间戳: edge_uuid={edge_uuid}, round={round_num}, graph_id={graph_id}")

    def _insert_new_edge(self, change: AttitudeChange, graph_id: str, project_id: str):
        edge_data = {
            "uuid": f"edge_{uuid.uuid4().hex[:16]}",
            "project_id": project_id,
            "graph_id": graph_id,
            "source_name": change.agent_name,
            "target_name": change.target_entity,
            "relation_name": change.new_attitude,
            "fact": change.evidence,
            "valid_at": change.round_num,
            "invalid_at": None,
            "expired_at": None,
            "created_at": datetime.now().isoformat(),
            "attributes": {"round_num": change.round_num, "confidence": 1.0},
        }
        logger.debug(f"待插入本地时序边: {edge_data}")

    def _update_entity_summary(self, entity_name: str, graph_id: str, project_id: str):
        edges = self._get_entity_edges(entity_name, graph_id, project_id)
        if not edges:
            logger.debug(f"实体无边，跳过摘要更新: {entity_name}")
            return

        edges_text = self._format_edges_for_summary(edges)
        prompt = f"""请根据以下关系信息，生成实体「{entity_name}」的最新摘要（1-2句话）。

当前有效关系：
{edges_text}

请直接返回摘要文本，不要包含其他内容。
"""
        try:
            response = self.llm_client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "你是一个专业的知识图谱摘要生成助手。"},
                    {"role": "user", "content": prompt},
                ],
                temperature=0.5,
                max_tokens=200,
            )
            new_summary = response.choices[0].message.content.strip()
            self._save_entity_summary(entity_name, new_summary, graph_id, project_id)
            logger.info(f"更新实体摘要: {entity_name}, summary={new_summary[:50]}...")
        except Exception as e:
            logger.error(f"更新实体摘要失败: {entity_name}, error={e}")

    def _get_entity_edges(self, entity_name: str, graph_id: str, project_id: str) -> List[Dict[str, Any]]:
        return []

    def _format_edges_for_summary(self, edges: List[Dict[str, Any]]) -> str:
        lines = []
        for edge in edges:
            source = edge.get("source_name", "")
            target = edge.get("target_name", "")
            relation = edge.get("relation_name", "")
            valid_at = edge.get("valid_at", "")
            invalid_at = edge.get("invalid_at", "")
            time_info = ""
            if valid_at:
                time_info = f"（第{valid_at}轮 至 第{invalid_at}轮）" if invalid_at else f"（第{valid_at}轮 至今）"
            lines.append(f"- {source} {relation} {target} {time_info}")
        return "\n".join(lines)

    def _save_entity_summary(self, entity_name: str, summary: str, graph_id: str, project_id: str):
        logger.debug(f"待保存实体摘要: {entity_name}, graph_id={graph_id}, project_id={project_id}")
