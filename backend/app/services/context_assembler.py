"""
Context Assembler - 将图谱数据组装成自然语言

把 Neo4j 返回的 JSON 格式数据翻译成 LLM 可以理解的自然语言描述。
这是 Zep Cloud 的核心功能之一：上下文自动组装。
"""

from typing import Dict, List, Any, Optional

from ..utils.logger import get_logger

logger = get_logger("mirofish.context_assembler")


class ContextAssembler:
    """上下文组装器 - 将图谱数据格式化成自然语言"""

    def __init__(self):
        """初始化组装器"""
        pass

    def assemble_entity_context(
        self,
        entity: Dict[str, Any],
        edges: Optional[List[Dict[str, Any]]] = None
    ) -> str:
        """
        组装实体的上下文描述

        Args:
            entity: 实体信息 {"name": "张三", "type": "Person", "summary": "..."}
            edges: 相关边列表 [{"source": "张三", "target": "李四", "type": "同事", ...}]

        Returns:
            自然语言描述，例如：
            "张三是一名工程师。与李四是同事关系（2024-01-01 至 2024-03-15），
             后因观点冲突疏远。对政策A持反对态度（2024-03-10 至今）。"
        """
        if not entity:
            return ""

        # 基础信息
        name = entity.get("name", "未知实体")
        entity_type = entity.get("type", "Entity")
        summary = entity.get("summary", "")

        # 开头
        parts = []
        if summary:
            parts.append(f"{name}{summary}")
        else:
            parts.append(f"{name}（类型：{entity_type}）")

        # 组装关系
        if edges:
            # 过滤掉已过期的边
            valid_edges = [e for e in edges if not e.get("expired_at")]

            if valid_edges:
                parts.append("\n\n关系：")
                for edge in valid_edges:
                    edge_desc = self._format_edge(edge)
                    if edge_desc:
                        parts.append(f"- {edge_desc}")

        return "\n".join(parts)

    def assemble_search_results(
        self,
        query: str,
        facts: Optional[List[str]] = None,
        edges: Optional[List[Dict[str, Any]]] = None,
        nodes: Optional[List[Dict[str, Any]]] = None
    ) -> str:
        """
        组装搜索结果

        Args:
            query: 搜索查询
            facts: 事实列表
            edges: 边列表
            nodes: 节点列表

        Returns:
            格式化的搜索结果文本
        """
        parts = [f"搜索「{query}」的结果：\n"]

        # 添加事实
        if facts:
            parts.append(f"\n相关事实（共 {len(facts)} 条）：")
            for i, fact in enumerate(facts[:10], 1):  # 最多显示10条
                parts.append(f"{i}. {fact}")

        # 添加节点
        if nodes:
            parts.append(f"\n相关实体（共 {len(nodes)} 个）：")
            for i, node in enumerate(nodes[:5], 1):  # 最多显示5个
                name = node.get("name", "未知")
                summary = node.get("summary", "")
                if summary:
                    parts.append(f"{i}. {name}: {summary}")
                else:
                    parts.append(f"{i}. {name}")

        # 添加边
        if edges:
            parts.append(f"\n相关关系（共 {len(edges)} 条）：")
            for i, edge in enumerate(edges[:5], 1):  # 最多显示5条
                edge_desc = self._format_edge(edge)
                if edge_desc:
                    parts.append(f"{i}. {edge_desc}")

        if not facts and not edges and not nodes:
            return f"未找到与「{query}」相关的信息。"

        return "\n".join(parts)

    def assemble_panorama_result(
        self,
        query: str,
        all_nodes: Optional[List[Dict[str, Any]]] = None,
        all_edges: Optional[List[Dict[str, Any]]] = None
    ) -> str:
        """
        组装全景搜索结果

        Args:
            query: 搜索查询
            all_nodes: 所有节点
            all_edges: 所有边

        Returns:
            全景搜索结果文本
        """
        node_count = len(all_nodes) if all_nodes else 0
        edge_count = len(all_edges) if all_edges else 0

        parts = [
            f"全景搜索「{query}」：",
            f"- 实体总数：{node_count}",
            f"- 关系总数：{edge_count}",
            ""
        ]

        # 统计实体类型
        if all_nodes:
            entity_types = {}
            for node in all_nodes:
                etype = node.get("type", "Entity")
                entity_types[etype] = entity_types.get(etype, 0) + 1

            parts.append("实体类型分布：")
            for etype, count in sorted(entity_types.items(), key=lambda x: x[1], reverse=True):
                parts.append(f"  - {etype}: {count}")

        # 统计关系类型
        if all_edges:
            parts.append("\n关系类型分布：")
            relation_types = {}
            for edge in all_edges:
                rtype = edge.get("type", "RELATED_TO")
                relation_types[rtype] = relation_types.get(rtype, 0) + 1

            for rtype, count in sorted(relation_types.items(), key=lambda x: x[1], reverse=True):
                parts.append(f"  - {rtype}: {count}")

        return "\n".join(parts)

    def assemble_insight_forge_result(
        self,
        query: str,
        semantic_facts: Optional[List[str]] = None,
        entity_insights: Optional[List[Dict[str, Any]]] = None,
        temporal_facts: Optional[List[str]] = None
    ) -> str:
        """
        组装深度洞察结果

        Args:
            query: 搜索查询
            semantic_facts: 语义事实
            entity_insights: 实体洞察
            temporal_facts: 时序事实

        Returns:
            深度洞察结果文本
        """
        parts = [f"深度洞察「{query}」：\n"]

        if semantic_facts:
            parts.append(f"语义事实（共 {len(semantic_facts)} 条）：")
            for i, fact in enumerate(semantic_facts[:10], 1):
                parts.append(f"{i}. {fact}")

        if entity_insights:
            parts.append(f"\n实体洞察（共 {len(entity_insights)} 个）：")
            for i, insight in enumerate(entity_insights[:5], 1):
                name = insight.get("name", "未知")
                summary = insight.get("summary", "")
                parts.append(f"{i}. {name}: {summary}")

        if temporal_facts:
            parts.append(f"\n时序事实（共 {len(temporal_facts)} 条）：")
            for i, fact in enumerate(temporal_facts[:10], 1):
                parts.append(f"{i}. {fact}")

        if not semantic_facts and not entity_insights and not temporal_facts:
            return f"未找到与「{query}」相关的深度洞察。"

        return "\n".join(parts)

    def assemble_timeline(
        self,
        entity_name: str,
        edges: List[Dict[str, Any]]
    ) -> str:
        """
        组装实体的时间线

        Args:
            entity_name: 实体名称
            edges: 按时间排序的边列表

        Returns:
            时间线文本
        """
        if not edges:
            return f"{entity_name} 暂无时间线记录。"

        parts = [f"{entity_name} 的时间线：\n"]

        # 按 valid_at 排序
        sorted_edges = sorted(
            edges,
            key=lambda e: e.get("valid_at", 0)
        )

        for edge in sorted_edges:
            valid_at = edge.get("valid_at", "未知时间")
            invalid_at = edge.get("invalid_at")
            expired_at = edge.get("expired_at")

            # 格式化时间范围
            if expired_at:
                time_range = f"[已过期] {valid_at} - {invalid_at}"
            elif invalid_at:
                time_range = f"{valid_at} - {invalid_at}"
            else:
                time_range = f"{valid_at} - 至今"

            # 格式化事实
            fact = edge.get("fact", "")
            parts.append(f"- {time_range}: {fact}")

        return "\n".join(parts)

    def _format_edge(self, edge: Dict[str, Any]) -> str:
        """
        格式化单条边

        Args:
            edge: 边信息

        Returns:
            格式化的边描述
        """
        source = edge.get("source_name") or edge.get("source", "")
        target = edge.get("target_name") or edge.get("target", "")
        rtype = edge.get("type", "相关")
        fact = edge.get("fact", "")

        valid_at = edge.get("valid_at")
        invalid_at = edge.get("invalid_at")

        # 基础描述
        if fact:
            desc = fact
        else:
            desc = f"{source} 与 {target} 是 {rtype} 关系"

        # 添加时间信息
        if valid_at:
            if invalid_at:
                desc += f"（{valid_at} 至 {invalid_at}）"
            else:
                desc += f"（{valid_at} 至今）"

        return desc

    def format_for_llm(
        self,
        data: Any,
        context_type: str = "general"
    ) -> str:
        """
        通用格式化方法，根据数据类型自动选择格式化策略

        Args:
            data: 要格式化的数据
            context_type: 上下文类型（general/entity/search/timeline）

        Returns:
            格式化后的文本
        """
        if context_type == "entity" and isinstance(data, dict):
            entity = data.get("entity", {})
            edges = data.get("edges", [])
            return self.assemble_entity_context(entity, edges)

        elif context_type == "search" and isinstance(data, dict):
            query = data.get("query", "")
            facts = data.get("facts", [])
            edges = data.get("edges", [])
            nodes = data.get("nodes", [])
            return self.assemble_search_results(query, facts, edges, nodes)

        elif context_type == "timeline" and isinstance(data, dict):
            entity_name = data.get("entity_name", "")
            edges = data.get("edges", [])
            return self.assemble_timeline(entity_name, edges)

        else:
            # 默认：尝试转成 JSON 字符串
            import json
            try:
                return json.dumps(data, ensure_ascii=False, indent=2)
            except:
                return str(data)
