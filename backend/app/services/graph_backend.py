"""
Graph Backend Abstraction Layer

提供统一的图谱操作接口，支持 Zep Cloud 和本地后端（Neo4j + Qdrant + Claude）无缝切换。
"""

import threading
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional

from ..config import Config
from ..utils.logger import get_logger

logger = get_logger("mirofish.graph_backend")


class GraphBackend(ABC):
    """图谱后端抽象接口"""

    @abstractmethod
    def create_graph(self, name: str, description: str = "") -> str:
        """创建图谱，返回 graph_id"""
        pass

    @abstractmethod
    def delete_graph(self, graph_id: str) -> bool:
        """删除图谱"""
        pass

    @abstractmethod
    def set_ontology(self, graph_id: str, ontology: Dict[str, Any]) -> bool:
        """设置图谱本体（实体类型、关系类型）"""
        pass

    @abstractmethod
    def add_text(
        self, 
        graph_id: str, 
        text: str, 
        metadata: Optional[Dict[str, Any]] = None
    ) -> bool:
        """添加文本到图谱，自动提取实体和关系"""
        pass

    @abstractmethod
    def search(
        self, 
        graph_id: str, 
        query: str, 
        limit: int = 10, 
        scope: str = "edges"
    ) -> List[Dict[str, Any]]:
        """语义搜索图谱"""
        pass

    @abstractmethod
    def get_graph_data(self, graph_id: str) -> Dict[str, Any]:
        """获取完整图谱数据（节点和边）"""
        pass

    @abstractmethod
    def get_all_nodes(self, graph_id: str) -> List[Dict[str, Any]]:
        """获取所有节点"""
        pass

    @abstractmethod
    def get_all_edges(self, graph_id: str) -> List[Dict[str, Any]]:
        """获取所有边"""
        pass

    @abstractmethod
    def get_entity_edges(self, graph_id: str, entity_uuid: str) -> List[Dict[str, Any]]:
        """获取实体的所有关系边"""
        pass


class ZepBackend(GraphBackend):
    """Zep Cloud 后端实现（保留兼容）"""

    def __init__(self):
        """初始化 Zep 后端"""
        try:
            from zep_cloud.client import Zep
            self.client = Zep(api_key=Config.ZEP_API_KEY)
            logger.info("Initialized ZepBackend")
        except Exception as e:
            logger.error(f"Failed to initialize ZepBackend: {e}")
            raise

    def create_graph(self, name: str, description: str = "") -> str:
        """创建 Zep 图谱"""
        import uuid
        graph_id = f"mirofish_{uuid.uuid4().hex[:16]}"
        self.client.graph.create(
            graph_id=graph_id,
            name=name,
            description=description or "MiroFish Social Simulation Graph"
        )
        return graph_id

    def delete_graph(self, graph_id: str) -> bool:
        """删除 Zep 图谱"""
        try:
            self.client.graph.delete(graph_id=graph_id)
            return True
        except Exception as e:
            logger.error(f"Failed to delete graph {graph_id}: {e}")
            return False

    def set_ontology(self, graph_id: str, ontology: Dict[str, Any]) -> bool:
        """设置 Zep 图谱本体"""
        try:
            from .graph_builder import GraphBuilderService
            builder = GraphBuilderService()
            builder.set_ontology(graph_id, ontology)
            return True
        except Exception as e:
            logger.error(f"Failed to set ontology for {graph_id}: {e}")
            return False

    def add_text(
        self, 
        graph_id: str, 
        text: str, 
        metadata: Optional[Dict[str, Any]] = None
    ) -> bool:
        """添加文本到 Zep 图谱"""
        try:
            from zep_cloud import EpisodeData
            episode = EpisodeData(data=text, type="text")
            self.client.graph.add(graph_id=graph_id, episodes=[episode])
            return True
        except Exception as e:
            logger.error(f"Failed to add text to {graph_id}: {e}")
            return False

    def search(
        self, 
        graph_id: str, 
        query: str, 
        limit: int = 10, 
        scope: str = "edges"
    ) -> List[Dict[str, Any]]:
        """Zep 语义搜索"""
        try:
            from .zep_tools import ZepToolsService
            tools = ZepToolsService()
            result = tools.search_graph(
                graph_id=graph_id, 
                query=query, 
                limit=limit, 
                scope=scope
            )
            return result.facts if hasattr(result, "facts") else []
        except Exception as e:
            logger.error(f"Search failed for {graph_id}: {e}")
            return []

    def get_graph_data(self, graph_id: str) -> Dict[str, Any]:
        """获取 Zep 图谱完整数据"""
        try:
            from .graph_builder import GraphBuilderService
            builder = GraphBuilderService()
            return builder.get_graph_data(graph_id)
        except Exception as e:
            logger.error(f"Failed to get graph data for {graph_id}: {e}")
            return {"nodes": [], "edges": [], "node_count": 0, "edge_count": 0}

    def get_all_nodes(self, graph_id: str) -> List[Dict[str, Any]]:
        """获取 Zep 图谱所有节点"""
        try:
            from ..utils.zep_paging import fetch_all_nodes
            nodes = fetch_all_nodes(self.client, graph_id)
            return [
                {
                    "uuid": n.uuid_,
                    "name": n.name,
                    "labels": n.labels,
                    "summary": n.summary,
                    "attributes": getattr(n, "attributes", {})
                }
                for n in nodes
            ]
        except Exception as e:
            logger.error(f"Failed to get nodes for {graph_id}: {e}")
            return []

    def get_all_edges(self, graph_id: str) -> List[Dict[str, Any]]:
        """获取 Zep 图谱所有边"""
        try:
            from ..utils.zep_paging import fetch_all_edges
            edges = fetch_all_edges(self.client, graph_id)
            return [
                {
                    "uuid": e.uuid_,
                    "name": e.name,
                    "fact": e.fact,
                    "source_node_uuid": e.source_node_uuid,
                    "target_node_uuid": e.target_node_uuid,
                    "valid_at": getattr(e, "valid_at", None),
                    "invalid_at": getattr(e, "invalid_at", None),
                    "expired_at": getattr(e, "expired_at", None)
                }
                for e in edges
            ]
        except Exception as e:
            logger.error(f"Failed to get edges for {graph_id}: {e}")
            return []

    def get_entity_edges(self, graph_id: str, entity_uuid: str) -> List[Dict[str, Any]]:
        """获取 Zep 实体的关系边"""
        try:
            edges = self.client.graph.node.get_entity_edges(node_uuid=entity_uuid)
            return [
                {
                    "uuid": e.uuid_,
                    "name": e.name,
                    "fact": e.fact,
                    "source_node_uuid": e.source_node_uuid,
                    "target_node_uuid": e.target_node_uuid
                }
                for e in edges
            ]
        except Exception as e:
            logger.error(f"Failed to get entity edges for {entity_uuid}: {e}")
            return []


class LocalBackend(GraphBackend):
    """本地后端实现（Neo4j + Qdrant + Claude）"""

    def __init__(self):
        """初始化本地后端"""
        try:
            from .local_graph_store import LocalNeo4jGraphStore
            from .local_vector_store import QdrantChunkStore
            from .claude_extractor import ClaudeExtractor
            from .context_assembler import ContextAssembler

            self.graph_store = LocalNeo4jGraphStore()
            self.vector_store = QdrantChunkStore()
            self.extractor = ClaudeExtractor()
            self.assembler = ContextAssembler()

            logger.info("Initialized LocalBackend (Neo4j + Qdrant + Claude)")
        except Exception as e:
            logger.error(f"Failed to initialize LocalBackend: {e}")
            raise

    def create_graph(self, name: str, description: str = "", project_id: str = "") -> str:
        """创建本地图谱"""
        return self.graph_store.create_graph(project_id=project_id, name=name, description=description)

    def delete_graph(self, graph_id: str) -> bool:
        """删除本地图谱"""
        return self.graph_store.delete_graph(graph_id=graph_id)

    def set_ontology(self, graph_id: str, ontology: Dict[str, Any]) -> bool:
        """设置本地图谱本体"""
        return self.graph_store.set_ontology(graph_id=graph_id, ontology=ontology)

    def _get_project_id(self, graph_id: str) -> str:
        """从 graph_id 获取 project_id"""
        with self.graph_store._driver.session(database=self.graph_store._database) as session:
            result = session.run(
                "MATCH (g:Graph {graph_id: $graph_id}) RETURN g.project_id AS project_id",
                graph_id=graph_id
            )
            record = result.single()
            if record:
                return record["project_id"]
            else:
                # 如果找不到，返回空字符串或抛出异常
                return ""

    def add_text(
        self, 
        graph_id: str, 
        text: str, 
        metadata: Optional[Dict[str, Any]] = None
    ) -> bool:
        """添加文本到本地图谱"""
        try:
            # 0. 获取 project_id
            project_id = self._get_project_id(graph_id)
            
            # 1. 获取本体
            ontology = self.graph_store.get_ontology(graph_id)

            # 2. 调用 Claude 提取实体和关系
            result = self.extractor.extract_entities_and_relations(text, ontology)

            # 3. 插入 Neo4j
            # 转换为 LocalEntity 对象
            from .local_graph_store import LocalEntity, LocalRelation
            local_entities = []
            for entity in result["entities"]:
                local_entities.append(LocalEntity(
                    project_id=project_id,
                    graph_id=graph_id,
                    name=entity.get("name", ""),
                    entity_type=entity.get("type", ""),
                    summary=entity.get("summary", ""),
                    attributes=entity.get("attributes", {})
                ))
            # 批量插入实体
            if local_entities:
                self.graph_store.upsert_entities(local_entities)
                
            # 转换为 LocalRelation 对象
            local_relations = []
            for relation in result["relations"]:
                # 需要找到 source 和 target 的 UUID
                source_entity = next((e for e in local_entities if e.name == relation.get("source")), None)
                target_entity = next((e for e in local_entities if e.name == relation.get("target")), None)
                
                if source_entity and target_entity:
                    local_relations.append(LocalRelation(
                        project_id=project_id,
                        graph_id=graph_id,
                        source_uuid=source_entity.uuid,
                        target_uuid=target_entity.uuid,
                        relation_name=relation.get("type", ""),
                        fact=relation.get("fact", "")
                    ))  
                    
            # 批量插入关系
            if local_relations:
                self.graph_store.upsert_relations(local_relations)

            # 4. 插入 Qdrant（向量存储）
            # TODO: 实现向量化和存储

            return True
        except Exception as e:
            logger.error(f"Failed to add text to {graph_id}: {e}")
            return False

    def search(
        self, 
        graph_id: str, 
        query: str, 
        limit: int = 10, 
        scope: str = "edges"
    ) -> List[Dict[str, Any]]:
        """本地语义搜索"""
        try:
            from .local_tools import LocalToolsService
            tools = LocalToolsService(
                graph_store=self.graph_store,
                vector_store=self.vector_store,
                assembler=self.assembler
            )
            result = tools.quick_search(
                graph_id=graph_id, 
                query=query, 
                limit=limit
            )
            return result.get("facts", [])
        except Exception as e:
            logger.error(f"Local search failed for {graph_id}: {e}")
            return []

    def get_graph_data(self, graph_id: str) -> Dict[str, Any]:
        """获取本地图谱完整数据"""
        return self.graph_store.get_graph_data(graph_id)

    def get_all_nodes(self, graph_id: str) -> List[Dict[str, Any]]:
        """获取本地图谱所有节点"""
        return self.graph_store.get_all_nodes(graph_id)

    def get_all_edges(self, graph_id: str) -> List[Dict[str, Any]]:
        """获取本地图谱所有边（自动过滤过期边）"""
        all_edges = self.graph_store.get_all_edges(graph_id)
        # 过滤掉 expired_at 不为空的边
        return [e for e in all_edges if not e.get("expired_at")]

    def get_entity_edges(self, graph_id: str, entity_uuid: str) -> List[Dict[str, Any]]:
        """获取本地实体的关系边"""
        return self.graph_store.get_entity_edges(graph_id, entity_uuid)


# 全局后端实例缓存
_backend_cache: Optional[GraphBackend] = None
_backend_cache_lock: threading.Lock = threading.Lock()


def get_backend() -> GraphBackend:
    """
    获取配置的图谱后端（单例模式）

    根据环境变量 GRAPH_BACKEND 返回对应的后端实例：
    - "local": 本地后端（Neo4j + Qdrant + Claude）
    - "zep": Zep Cloud 后端

    Returns:
        GraphBackend 实例
    """
    global _backend_cache

    # 使用双重检查锁定模式
    if _backend_cache is not None:
        return _backend_cache

    with _backend_cache_lock:
        # 再次检查（可能在等待锁的过程中已经被初始化）
        if _backend_cache is not None:
            return _backend_cache

        backend_type = getattr(Config, "GRAPH_BACKEND", "local").lower()

        if backend_type == "local":
            logger.info("Using LocalBackend (Neo4j + Qdrant + Claude)")
            _backend_cache = LocalBackend()
        else:
            logger.info("Using ZepBackend (Zep Cloud)")
            _backend_cache = ZepBackend()

        return _backend_cache
