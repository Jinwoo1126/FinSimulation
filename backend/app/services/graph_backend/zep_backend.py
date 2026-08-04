"""Zep Cloud 기반 그래프 백엔드.

기존 동작을 그대로 옮긴 구현이다. 백엔드 전환 여부와 무관하게
지금까지와 같은 결과가 나와야 한다.
"""

import logging
import uuid as uuid_lib
import warnings
from typing import Any, Dict, List, Optional

from zep_cloud import EntityEdgeSourceTarget, EpisodeData
from zep_cloud.client import Zep

from ...config import Config
from ...utils.zep_paging import fetch_all_edges, fetch_all_nodes
from .base import GraphBackend, GraphEdge, GraphNode, GraphSearchResult
from .ontology_store import OntologyStore

logger = logging.getLogger(__name__)

# Zep이 예약해 둔 이름. 엔터티 속성명으로 쓸 수 없다.
RESERVED_ATTR_NAMES = {
    'uuid', 'name', 'group_id', 'name_embedding', 'summary', 'created_at',
}


def _safe_attr_name(attr_name: str) -> str:
    """예약 이름을 충돌하지 않는 이름으로 바꾼다."""
    if attr_name.lower() in RESERVED_ATTR_NAMES:
        return f"entity_{attr_name}"
    return attr_name


def _str_or_none(value: Any) -> Optional[str]:
    if value is None:
        return None
    return value if isinstance(value, str) else str(value)


class ZepGraphBackend(GraphBackend):
    """Zep Cloud를 저장소로 쓰는 백엔드."""

    name = "zep"
    # Zep은 에피소드를 서버에서 비동기로 처리한다.
    processes_synchronously = False

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or Config.ZEP_API_KEY
        if not self.api_key:
            raise ValueError("ZEP_API_KEY가 설정되지 않았습니다")
        self.client = Zep(api_key=self.api_key)
        # Zep은 온톨로지를 자체 보관하지만 되읽는 API가 없다.
        # 백엔드 간 동작을 맞추기 위해 정의 원본을 로컬에도 남긴다.
        self._ontology = OntologyStore()

    # ---------- 그래프 수명주기 ----------

    def create_graph(self, name: str, description: str = "") -> str:
        graph_id = f"mirofish_{uuid_lib.uuid4().hex[:16]}"
        self.client.graph.create(
            graph_id=graph_id,
            name=name,
            description=description or "MiroFish Social Simulation Graph",
        )
        return graph_id

    def delete_graph(self, graph_id: str) -> None:
        self.client.graph.delete(graph_id=graph_id)
        self._ontology.delete(graph_id)

    # ---------- 온톨로지 ----------

    def set_ontology(self, graph_id: str, ontology: Dict[str, Any]) -> None:
        from pydantic import Field
        from zep_cloud.external_clients.ontology import (
            EdgeModel, EntityModel, EntityText,
        )

        # Pydantic v2에서 Field(default=None) 사용 시 나오는 경고를 숨긴다.
        # Zep SDK가 요구하는 형태이고 동적 클래스 생성 과정에서만 발생한다.
        warnings.filterwarnings('ignore', category=UserWarning, module='pydantic')

        entity_types: Dict[str, Any] = {}
        for entity_def in ontology.get("entity_types", []):
            type_name = entity_def["name"]
            description = entity_def.get("description", f"A {type_name} entity.")

            attrs: Dict[str, Any] = {"__doc__": description}
            annotations: Dict[str, Any] = {}
            for attr_def in entity_def.get("attributes", []):
                attr_name = _safe_attr_name(attr_def["name"])
                attrs[attr_name] = Field(
                    description=attr_def.get("description", attr_name), default=None
                )
                annotations[attr_name] = Optional[EntityText]
            attrs["__annotations__"] = annotations

            entity_class = type(type_name, (EntityModel,), attrs)
            entity_class.__doc__ = description
            entity_types[type_name] = entity_class

        edge_definitions: Dict[str, Any] = {}
        for edge_def in ontology.get("edge_types", []):
            type_name = edge_def["name"]
            description = edge_def.get("description", f"A {type_name} relationship.")

            attrs = {"__doc__": description}
            annotations = {}
            for attr_def in edge_def.get("attributes", []):
                attr_name = _safe_attr_name(attr_def["name"])
                attrs[attr_name] = Field(
                    description=attr_def.get("description", attr_name), default=None
                )
                annotations[attr_name] = Optional[str]
            attrs["__annotations__"] = annotations

            class_name = ''.join(w.capitalize() for w in type_name.split('_'))
            edge_class = type(class_name, (EdgeModel,), attrs)
            edge_class.__doc__ = description

            source_targets = [
                EntityEdgeSourceTarget(
                    source=st.get("source", "Entity"),
                    target=st.get("target", "Entity"),
                )
                for st in edge_def.get("source_targets", [])
            ]
            if source_targets:
                edge_definitions[type_name] = (edge_class, source_targets)

        if entity_types or edge_definitions:
            self.client.graph.set_ontology(
                graph_ids=[graph_id],
                entities=entity_types or None,
                edges=edge_definitions or None,
            )

        self._ontology.save(graph_id, ontology)

    def get_ontology(self, graph_id: str) -> Optional[Dict[str, Any]]:
        return self._ontology.load(graph_id)

    # ---------- 데이터 추가 ----------

    def add_text(self, graph_id: str, text: str) -> Optional[str]:
        result = self.client.graph.add(graph_id=graph_id, type="text", data=text)
        return getattr(result, 'uuid_', None) or getattr(result, 'uuid', None)

    def add_text_batch(self, graph_id: str, texts: List[str]) -> List[str]:
        episodes = [EpisodeData(data=text, type="text") for text in texts]
        result = self.client.graph.add_batch(graph_id=graph_id, episodes=episodes)

        episode_uuids: List[str] = []
        if result and isinstance(result, list):
            for episode in result:
                ep_uuid = (
                    getattr(episode, 'uuid_', None) or getattr(episode, 'uuid', None)
                )
                if ep_uuid:
                    episode_uuids.append(ep_uuid)
        return episode_uuids

    def get_node(self, node_uuid: str) -> Optional[GraphNode]:
        raw = self.client.graph.node.get(uuid_=node_uuid)
        return self._to_node(raw) if raw else None

    def is_episode_processed(self, episode_uuid: str) -> bool:
        try:
            episode = self.client.graph.episode.get(uuid_=episode_uuid)
            return bool(getattr(episode, 'processed', False))
        except Exception:
            # 단건 조회 실패는 아직 처리 중인 것으로 본다.
            return False

    # ---------- 검색/조회 ----------

    def search(
        self,
        graph_id: str,
        query: str,
        limit: int = 10,
        scope: str = "edges",
        reranker: Optional[str] = None,
    ) -> GraphSearchResult:
        kwargs: Dict[str, Any] = {
            "graph_id": graph_id,
            "query": query,
            "limit": limit,
            "scope": scope,
        }
        if reranker:
            kwargs["reranker"] = reranker

        raw = self.client.graph.search(**kwargs)
        return GraphSearchResult(
            nodes=[self._to_node(n) for n in (getattr(raw, 'nodes', None) or [])],
            edges=[self._to_edge(e) for e in (getattr(raw, 'edges', None) or [])],
        )

    def list_nodes(self, graph_id: str, max_items: int = 2000) -> List[GraphNode]:
        raw_nodes = fetch_all_nodes(self.client, graph_id, max_items=max_items)
        return [self._to_node(n) for n in raw_nodes]

    def list_edges(self, graph_id: str, max_items: int = 5000) -> List[GraphEdge]:
        raw_edges = fetch_all_edges(self.client, graph_id)
        return [self._to_edge(e) for e in raw_edges[:max_items]]

    # ---------- 변환 ----------

    @staticmethod
    def _to_node(raw: Any) -> GraphNode:
        return GraphNode(
            uuid=getattr(raw, 'uuid_', None) or getattr(raw, 'uuid', '') or '',
            name=getattr(raw, 'name', '') or '',
            labels=list(getattr(raw, 'labels', None) or []),
            summary=getattr(raw, 'summary', '') or '',
            attributes=dict(getattr(raw, 'attributes', None) or {}),
            created_at=_str_or_none(getattr(raw, 'created_at', None)),
        )

    @staticmethod
    def _to_edge(raw: Any) -> GraphEdge:
        episodes = getattr(raw, 'episodes', None) or getattr(raw, 'episode_ids', None)
        return GraphEdge(
            uuid=getattr(raw, 'uuid_', None) or getattr(raw, 'uuid', '') or '',
            name=getattr(raw, 'name', '') or '',
            fact=getattr(raw, 'fact', '') or '',
            source_node_uuid=getattr(raw, 'source_node_uuid', '') or '',
            target_node_uuid=getattr(raw, 'target_node_uuid', '') or '',
            fact_type=getattr(raw, 'fact_type', None),
            created_at=_str_or_none(getattr(raw, 'created_at', None)),
            valid_at=_str_or_none(getattr(raw, 'valid_at', None)),
            invalid_at=_str_or_none(getattr(raw, 'invalid_at', None)),
            expired_at=_str_or_none(getattr(raw, 'expired_at', None)),
            episodes=list(episodes or []),
            attributes=dict(getattr(raw, 'attributes', None) or {}),
        )
