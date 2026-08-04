"""그래프 백엔드 공통 인터페이스.

이 프로젝트는 지식 그래프를 Zep Cloud에 저장해 왔다. 로컬 실행을 위해
Neo4j(Graphiti)로도 돌릴 수 있게 하려고, 그래프 연산을 이 인터페이스 뒤로 모았다.

노드/엣지 타입은 Zep SDK 객체와 **속성 이름을 맞춰 두었다**. 기존 코드가
``getattr(node, 'uuid_')`` 처럼 Zep 객체를 직접 들여다보기 때문에, 백엔드를
바꿔도 호출부를 고치지 않아도 되도록 하기 위함이다.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional


@dataclass
class GraphNode:
    """그래프 노드(엔터티)."""

    uuid: str
    name: str = ""
    labels: List[str] = field(default_factory=list)
    summary: str = ""
    attributes: Dict[str, Any] = field(default_factory=dict)
    created_at: Optional[str] = None

    @property
    def uuid_(self) -> str:
        """Zep SDK 호환 별칭. 기존 호출부가 이 이름으로 접근한다."""
        return self.uuid


@dataclass
class GraphEdge:
    """그래프 엣지(사실/관계).

    시간 필드는 Zep과 Graphiti 양쪽 모두 같은 의미로 쓴다.
      valid_at   : 사실이 성립하기 시작한 시점
      invalid_at : 사실이 더 이상 성립하지 않게 된 시점
      expired_at : 새로운 사실로 대체되어 무효화된 시점
    """

    uuid: str
    name: str = ""
    fact: str = ""
    source_node_uuid: str = ""
    target_node_uuid: str = ""
    source_node_name: Optional[str] = None
    target_node_name: Optional[str] = None
    fact_type: Optional[str] = None
    created_at: Optional[str] = None
    valid_at: Optional[str] = None
    invalid_at: Optional[str] = None
    expired_at: Optional[str] = None
    episodes: List[str] = field(default_factory=list)
    attributes: Dict[str, Any] = field(default_factory=dict)

    @property
    def uuid_(self) -> str:
        """Zep SDK 호환 별칭."""
        return self.uuid

    @property
    def episode_ids(self) -> List[str]:
        """Zep SDK 호환 별칭."""
        return self.episodes


@dataclass
class GraphSearchResult:
    """검색 결과."""

    nodes: List[GraphNode] = field(default_factory=list)
    edges: List[GraphEdge] = field(default_factory=list)


class GraphBackend(ABC):
    """지식 그래프 저장소 인터페이스.

    구현체는 Zep Cloud(``ZepGraphBackend``)와 Neo4j(``Neo4jGraphBackend``)가 있다.
    """

    #: 사람이 읽을 수 있는 백엔드 이름. 로그와 상태 표시에 쓴다.
    name: str = "unknown"

    #: True면 ``add_text*`` 가 반환된 시점에 그래프 반영이 끝나 있다.
    #: Zep은 서버에서 비동기로 처리하므로 False이고, 호출자가 처리 완료를
    #: 기다려야 한다. Graphiti는 동기라 True다.
    processes_synchronously: bool = False

    @abstractmethod
    def create_graph(self, name: str, description: str = "") -> str:
        """그래프를 만들고 graph_id를 반환한다."""

    @abstractmethod
    def set_ontology(self, graph_id: str, ontology: Dict[str, Any]) -> None:
        """그래프의 온톨로지(엔터티/엣지 타입)를 설정한다.

        구현체는 이 정의를 **영속**시켜야 한다. 이후의 추가/검색 호출에서
        다시 사용할 수 있어야 하며, 호출자는 매번 넘기지 않는다.
        """

    @abstractmethod
    def get_ontology(self, graph_id: str) -> Optional[Dict[str, Any]]:
        """저장된 온톨로지를 반환한다. 없으면 None."""

    @abstractmethod
    def add_text(self, graph_id: str, text: str) -> Optional[str]:
        """텍스트 한 건을 그래프에 넣고 episode uuid를 반환한다."""

    @abstractmethod
    def add_text_batch(self, graph_id: str, texts: List[str]) -> List[str]:
        """텍스트 여러 건을 한 번에 넣고 episode uuid 목록을 반환한다."""

    @abstractmethod
    def search(
        self,
        graph_id: str,
        query: str,
        limit: int = 10,
        scope: str = "edges",
        reranker: Optional[str] = None,
    ) -> GraphSearchResult:
        """그래프를 검색한다.

        Args:
            scope: ``"edges"``(사실) 또는 ``"nodes"``(엔터티)
            reranker: ``"rrf"`` / ``"cross_encoder"`` 등. 지원하지 않는 백엔드는 무시한다.
        """

    @abstractmethod
    def list_nodes(self, graph_id: str, max_items: int = 2000) -> List[GraphNode]:
        """그래프의 노드를 모두 조회한다."""

    @abstractmethod
    def list_edges(self, graph_id: str, max_items: int = 5000) -> List[GraphEdge]:
        """그래프의 엣지를 모두 조회한다."""

    @abstractmethod
    def delete_graph(self, graph_id: str) -> None:
        """그래프를 삭제한다."""

    def get_node(self, node_uuid: str) -> Optional[GraphNode]:
        """uuid로 노드 한 건을 조회한다. 없으면 None."""
        raise NotImplementedError

    def is_episode_processed(self, episode_uuid: str) -> bool:
        """에피소드가 그래프에 반영됐는지 확인한다.

        동기 백엔드는 항상 True다. 비동기 백엔드만 실제로 조회한다.
        """
        return True

    def close(self) -> None:
        """자원을 정리한다. 필요한 백엔드만 재정의한다."""
        return None
