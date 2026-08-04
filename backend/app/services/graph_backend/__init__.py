"""그래프 백엔드 선택.

``GRAPH_BACKEND`` 환경변수로 저장소를 고른다.

  zep    : Zep Cloud (기본, 기존 동작)
  neo4j  : Graphiti + Neo4j (로컬 실행)
"""

import logging
import os
import threading
from typing import Optional

from .base import GraphBackend, GraphEdge, GraphNode, GraphSearchResult

logger = logging.getLogger(__name__)

__all__ = [
    "GraphBackend",
    "GraphNode",
    "GraphEdge",
    "GraphSearchResult",
    "get_graph_backend",
    "reset_graph_backend",
]

_backend: Optional[GraphBackend] = None
_lock = threading.Lock()


def _create_backend() -> GraphBackend:
    kind = (os.environ.get("GRAPH_BACKEND") or "zep").strip().lower()

    if kind == "neo4j":
        from .neo4j_backend import Neo4jGraphBackend

        logger.info("그래프 백엔드: Neo4j (Graphiti)")
        return Neo4jGraphBackend()

    if kind != "zep":
        logger.warning(f"알 수 없는 GRAPH_BACKEND='{kind}', zep으로 대체합니다")

    from .zep_backend import ZepGraphBackend

    logger.info("그래프 백엔드: Zep Cloud")
    return ZepGraphBackend()


def get_graph_backend() -> GraphBackend:
    """설정된 그래프 백엔드를 반환한다(프로세스당 하나만 만든다)."""
    global _backend
    if _backend is None:
        with _lock:
            if _backend is None:
                _backend = _create_backend()
    return _backend


def reset_graph_backend() -> None:
    """백엔드를 해제한다. 테스트와 설정 변경 시 사용한다."""
    global _backend
    with _lock:
        if _backend is not None:
            try:
                _backend.close()
            except Exception as e:
                logger.warning(f"그래프 백엔드 종료 중 오류: {e}")
        _backend = None
