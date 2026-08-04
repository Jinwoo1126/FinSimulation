"""Graphiti + Neo4j 기반 그래프 백엔드.

Zep Cloud 대신 로컬에서 돌리기 위한 구현이다. Graphiti는 Zep이 공개한
오픈소스 코어라 시간 모델(valid_at/invalid_at/expired_at)과 하이브리드 검색이
Zep Cloud와 같다.

Zep과의 구조적 차이를 여기서 흡수한다.

1. Graphiti API는 전부 async 인데 이 프로젝트는 동기 코드다.
   전용 이벤트 루프를 백그라운드 스레드에 하나 띄워 재사용한다.
   호출마다 ``asyncio.run`` 을 쓰면 매번 루프와 커넥션을 새로 만들게 된다.

2. Graphiti는 온톨로지를 저장하지 않고 호출 인자로만 받는다.
   ``OntologyStore`` 에 정의를 남겨 두고, 추가/검색 때마다 Pydantic 모델로
   복원해 넘긴다. 호출자 입장에서는 Zep과 똑같이 ``set_ontology`` 한 번이면 된다.

3. Zep의 graph_id 는 Graphiti 의 group_id 에 대응한다.
"""

import asyncio
import atexit
import json
import logging
import os
import re
import threading
import uuid as uuid_lib
from concurrent.futures import Future
from datetime import datetime, timezone
from typing import Any, Awaitable, Dict, List, Optional, Tuple, Type

from pydantic import BaseModel, Field, create_model

from .base import GraphBackend, GraphEdge, GraphNode, GraphSearchResult
from .ontology_store import OntologyStore

logger = logging.getLogger(__name__)


def _strip_code_fences(text: str) -> str:
    """```json 펜스로 감싼 응답에서 본문만 꺼낸다."""
    stripped = (text or "").strip()
    if stripped.startswith("```"):
        stripped = re.sub(r"^```[a-zA-Z0-9_-]*[ \t]*\r?\n?", "", stripped)
        stripped = re.sub(r"\r?\n?```[ \t]*$", "", stripped)
    return stripped.strip()


def _env(name: str, default: str = "") -> str:
    return (os.environ.get(name) or default).strip()


class _LoopRunner:
    """동기 코드에서 코루틴을 돌리기 위한 전용 이벤트 루프.

    백그라운드 스레드에 루프 하나를 띄워 두고 재사용한다. Neo4j 드라이버와
    HTTP 커넥션이 유지되므로 호출마다 루프를 새로 만드는 것보다 훨씬 낫다.
    """

    def __init__(self) -> None:
        self._loop = asyncio.new_event_loop()
        self._thread = threading.Thread(
            target=self._run, name="graphiti-loop", daemon=True
        )
        self._thread.start()

    def _run(self) -> None:
        asyncio.set_event_loop(self._loop)
        self._loop.run_forever()

    def run(self, coro: Awaitable[Any], timeout: Optional[float] = None) -> Any:
        future: Future = asyncio.run_coroutine_threadsafe(coro, self._loop)
        return future.result(timeout)

    def close(self) -> None:
        if self._loop.is_closed():
            return
        self._loop.call_soon_threadsafe(self._loop.stop)
        self._thread.join(timeout=5)
        self._loop.close()


def _null_required_fields(schema: Dict[str, Any], value: Any, path: str = "") -> List[str]:
    """스키마가 필수로 선언한 필드 중 값이 null인 곳을 찾는다.

    로컬 모델은 grammar-constrained decoding이 없으면 필수 필드에 null을 넣곤 한다.
    Graphiti는 이때 재시도 없이 검증 오류를 던지므로, 미리 잡아내기 위한 검사다.
    """
    problems: List[str] = []
    if not isinstance(schema, dict):
        return problems

    if schema.get("type") == "array" or "items" in schema:
        items_schema = schema.get("items") or {}
        if isinstance(value, list):
            for i, item in enumerate(value):
                problems += _null_required_fields(items_schema, item, f"{path}[{i}]")
        return problems

    properties = schema.get("properties")
    if not isinstance(properties, dict):
        return problems
    if not isinstance(value, dict):
        return problems

    required = schema.get("required") or []
    for key in required:
        if value.get(key, None) is None:
            problems.append(f"{path}.{key}".lstrip("."))

    for key, sub_schema in properties.items():
        if key in value:
            problems += _null_required_fields(sub_schema, value[key], f"{path}.{key}".lstrip("."))
    return problems


class _ExtraBodyCompletions:
    """``chat.completions.create`` 를 감싸 두 가지를 보강한다.

    1. extra_body 주입 (thinking 끄기)
    2. 스키마 필수 필드에 null이 온 응답 재시도

    2번이 필요한 이유는 oMLX가 grammar-constrained decoding을 지원하지 않아
    구조화 출력이 "부탁"에 그치기 때문이다. Graphiti는 검증 실패 시 재시도하지
    않고 바로 예외를 던져 그래프 구축 전체가 중단된다.
    """

    def __init__(self, inner: Any, extra_body: Dict[str, Any], max_attempts: int = 3):
        self._inner = inner
        self._extra_body = extra_body
        self._max_attempts = max(1, max_attempts)

    @staticmethod
    def _schema_of(response_format: Any) -> Optional[Dict[str, Any]]:
        if not isinstance(response_format, dict):
            return None
        if response_format.get("type") != "json_schema":
            return None
        return (response_format.get("json_schema") or {}).get("schema")

    async def create(self, **kwargs: Any) -> Any:
        merged = dict(self._extra_body)
        merged.update(kwargs.pop("extra_body", None) or {})
        schema = self._schema_of(kwargs.get("response_format"))

        response = None
        for attempt in range(self._max_attempts):
            response = await self._inner.create(extra_body=merged, **kwargs)
            if schema is None:
                return response

            content = response.choices[0].message.content or ""
            try:
                parsed = json.loads(_strip_code_fences(content))
            except (ValueError, IndexError, AttributeError):
                # 파싱 자체가 안 되면 Graphiti가 자체 처리(코드펜스 제거 등)를 하므로
                # 여기서는 판단하지 않고 그대로 넘긴다.
                return response

            problems = _null_required_fields(schema, parsed)
            if not problems:
                return response

            logger.warning(
                f"구조화 출력에 필수 필드 누락({', '.join(problems[:5])}), "
                f"재시도 {attempt + 1}/{self._max_attempts}"
            )

        # 끝내 실패하면 마지막 응답을 넘겨 Graphiti가 오류를 내게 둔다.
        return response

    def __getattr__(self, item: str) -> Any:
        return getattr(self._inner, item)


class _ExtraBodyChat:
    def __init__(self, inner: Any, extra_body: Dict[str, Any]):
        self._inner = inner
        self.completions = _ExtraBodyCompletions(inner.completions, extra_body)

    def __getattr__(self, item: str) -> Any:
        return getattr(self._inner, item)


class _ExtraBodyOpenAI:
    """추론 모델의 thinking을 끄기 위해 요청 본문에 인자를 주입하는 프록시.

    Graphiti의 ``OpenAIGenericClient`` 는 ``chat.completions.create`` 를 부를 때
    ``extra_body`` 를 넣지 않는다. 그래서 oMLX 같은 백엔드에서 thinking이 켜진 채로
    돌고, 두 문장 추출에 수천 토큰을 쓰게 된다.
    Graphiti가 커스텀 client 객체를 받아주므로 이 프록시를 대신 넘긴다.
    """

    def __init__(self, inner: Any, extra_body: Dict[str, Any]):
        self._inner = inner
        self.chat = _ExtraBodyChat(inner.chat, extra_body)

    def __getattr__(self, item: str) -> Any:
        return getattr(self._inner, item)


class Neo4jGraphBackend(GraphBackend):
    """Graphiti(Neo4j)를 저장소로 쓰는 백엔드."""

    name = "neo4j"
    # Graphiti는 add_episode 가 끝나면 그래프 반영도 끝나 있다.
    processes_synchronously = True

    def __init__(self) -> None:
        self._ontology = OntologyStore()
        self._runner = _LoopRunner()
        self._graphiti: Any = None
        self._init_lock = threading.Lock()
        self._indices_built = False
        # 온톨로지 JSON -> Pydantic 모델 변환 결과를 재사용한다.
        self._type_cache: Dict[str, Tuple[dict, dict, dict]] = {}
        atexit.register(self.close)

    # ---------- 초기화 ----------

    def _client(self) -> Any:
        if self._graphiti is not None:
            return self._graphiti

        with self._init_lock:
            if self._graphiti is not None:
                return self._graphiti

            from graphiti_core import Graphiti
            from graphiti_core.embedder.openai import (
                OpenAIEmbedder, OpenAIEmbedderConfig,
            )
            from graphiti_core.llm_client.config import LLMConfig
            from graphiti_core.llm_client.openai_generic_client import (
                OpenAIGenericClient,
            )

            # 엔터티/관계 추출용 LLM. Zep에서는 서버가 하던 일이라
            # 이 백엔드에서는 여기 지정한 모델이 그래프 구축 속도를 좌우한다.
            llm_config = LLMConfig(
                api_key=_env("GRAPH_LLM_API_KEY") or _env("LLM_API_KEY", "local"),
                model=_env("GRAPH_LLM_MODEL") or _env("LLM_MODEL_NAME"),
                base_url=_env("GRAPH_LLM_BASE_URL") or _env("LLM_BASE_URL"),
            )
            # Graphiti는 요청에 extra_body를 넣지 않아 thinking이 켜진 채로 돈다.
            # 추출 한 번에 수천 토큰을 낭비하므로 프록시로 주입한다.
            llm_client_obj: Any = None
            if _env("GRAPH_DISABLE_THINKING", "true").lower() in ("1", "true", "yes", "on"):
                from openai import AsyncOpenAI

                llm_client_obj = _ExtraBodyOpenAI(
                    AsyncOpenAI(
                        api_key=llm_config.api_key or "local",
                        base_url=llm_config.base_url,
                    ),
                    {"chat_template_kwargs": {"enable_thinking": False}},
                )

            llm = OpenAIGenericClient(config=llm_config, client=llm_client_obj)

            # 임베딩은 별도 모델이 필요하다. 채팅 모델은 임베딩을 내지 못한다.
            embedder = OpenAIEmbedder(config=OpenAIEmbedderConfig(
                api_key=_env("GRAPH_EMBEDDING_API_KEY", "local"),
                embedding_model=_env("GRAPH_EMBEDDING_MODEL", "embeddinggemma:latest"),
                embedding_dim=int(_env("GRAPH_EMBEDDING_DIM", "768")),
                base_url=_env("GRAPH_EMBEDDING_BASE_URL",
                              "http://host.docker.internal:11434/v1"),
            ))

            # cross_encoder를 넘기지 않으면 Graphiti가 OpenAI 기본 클라이언트를
            # 만들면서 OPENAI_API_KEY를 요구한다. 실제로 쓰지 않더라도 초기화
            # 시점에 필요하므로 로컬 엔드포인트로 맞춰 준다.
            from graphiti_core.cross_encoder.openai_reranker_client import (
                OpenAIRerankerClient,
            )
            cross_encoder = OpenAIRerankerClient(config=llm_config)

            client = Graphiti(
                uri=_env("NEO4J_URI", "bolt://host.docker.internal:7687"),
                user=_env("NEO4J_USER", "neo4j"),
                password=_env("NEO4J_PASSWORD", "neo4j"),
                llm_client=llm,
                embedder=embedder,
                cross_encoder=cross_encoder,
            )
            self._graphiti = client

        self._ensure_indices()
        return self._graphiti

    def _ensure_indices(self) -> None:
        """인덱스/제약을 한 번만 만든다."""
        if self._indices_built:
            return
        try:
            self._runner.run(self._graphiti.build_indices_and_constraints())
            self._indices_built = True
        except Exception as e:
            # 이미 만들어져 있으면 실패할 수 있다. 치명적이지 않다.
            logger.warning(f"인덱스 생성 생략: {e}")
            self._indices_built = True

    # ---------- 그래프 수명주기 ----------

    def create_graph(self, name: str, description: str = "") -> str:
        # Graphiti에는 그래프 생성 개념이 없다. group_id가 곧 네임스페이스다.
        graph_id = f"mirofish_{uuid_lib.uuid4().hex[:16]}"
        self._client()  # 연결과 인덱스를 미리 준비한다
        logger.info(f"그래프 네임스페이스 생성: {graph_id} ({name})")
        return graph_id

    def delete_graph(self, graph_id: str) -> None:
        client = self._client()
        # group_id 에 속한 노드/엣지/에피소드를 모두 지운다.
        self._runner.run(client.driver.execute_query(
            """
            MATCH (n {group_id: $group_id})
            DETACH DELETE n
            """,
            group_id=graph_id,
        ))
        self._ontology.delete(graph_id)
        self._type_cache.pop(graph_id, None)

    # ---------- 온톨로지 ----------

    def set_ontology(self, graph_id: str, ontology: Dict[str, Any]) -> None:
        # Graphiti는 온톨로지를 보관하지 않는다. 우리가 저장했다가 매 호출에 넘긴다.
        self._ontology.save(graph_id, ontology)
        self._type_cache.pop(graph_id, None)

    def get_ontology(self, graph_id: str) -> Optional[Dict[str, Any]]:
        return self._ontology.load(graph_id)

    def _types_for(self, graph_id: str) -> Tuple[dict, dict, dict]:
        """저장된 온톨로지를 Graphiti가 요구하는 형태로 복원한다.

        Returns:
            (entity_types, edge_types, edge_type_map)
        """
        cached = self._type_cache.get(graph_id)
        if cached is not None:
            return cached

        ontology = self._ontology.load(graph_id) or {}
        entity_types: Dict[str, Type[BaseModel]] = {}
        edge_types: Dict[str, Type[BaseModel]] = {}
        edge_type_map: Dict[Tuple[str, str], List[str]] = {}

        for entity_def in ontology.get("entity_types", []):
            type_name = entity_def["name"]
            fields = {
                attr["name"]: (
                    Optional[str],
                    Field(default=None, description=attr.get("description", attr["name"])),
                )
                for attr in entity_def.get("attributes", [])
            }
            model = create_model(type_name, **fields)  # type: ignore[call-overload]
            model.__doc__ = entity_def.get("description", f"A {type_name} entity.")
            entity_types[type_name] = model

        for edge_def in ontology.get("edge_types", []):
            type_name = edge_def["name"]
            fields = {
                attr["name"]: (
                    Optional[str],
                    Field(default=None, description=attr.get("description", attr["name"])),
                )
                for attr in edge_def.get("attributes", [])
            }
            class_name = ''.join(w.capitalize() for w in type_name.split('_')) or type_name
            model = create_model(class_name, **fields)  # type: ignore[call-overload]
            model.__doc__ = edge_def.get("description", f"A {type_name} relationship.")
            edge_types[type_name] = model

            # Zep의 source_targets가 Graphiti의 edge_type_map에 대응한다.
            for st in edge_def.get("source_targets", []):
                key = (st.get("source", "Entity"), st.get("target", "Entity"))
                edge_type_map.setdefault(key, []).append(type_name)

        result = (entity_types, edge_types, edge_type_map)
        self._type_cache[graph_id] = result
        return result

    # ---------- 데이터 추가 ----------

    def add_text(self, graph_id: str, text: str) -> Optional[str]:
        from graphiti_core.nodes import EpisodeType

        client = self._client()
        entity_types, edge_types, edge_type_map = self._types_for(graph_id)

        result = self._runner.run(client.add_episode(
            name=f"episode-{uuid_lib.uuid4().hex[:8]}",
            episode_body=text,
            source_description="MiroFish",
            reference_time=datetime.now(timezone.utc),
            source=EpisodeType.text,
            group_id=graph_id,
            entity_types=entity_types or None,
            edge_types=edge_types or None,
            edge_type_map=edge_type_map or None,
        ))
        episode = getattr(result, 'episode', None)
        return getattr(episode, 'uuid', None) if episode else None

    def add_text_batch(self, graph_id: str, texts: List[str]) -> List[str]:
        from graphiti_core.nodes import EpisodeType
        from graphiti_core.utils.bulk_utils import RawEpisode

        if not texts:
            return []

        client = self._client()
        entity_types, edge_types, edge_type_map = self._types_for(graph_id)
        now = datetime.now(timezone.utc)

        episodes = [
            RawEpisode(
                name=f"episode-{uuid_lib.uuid4().hex[:8]}",
                content=text,
                source_description="MiroFish",
                source=EpisodeType.text,
                reference_time=now,
            )
            for text in texts
        ]

        result = self._runner.run(client.add_episode_bulk(
            bulk_episodes=episodes,
            group_id=graph_id,
            entity_types=entity_types or None,
            edge_types=edge_types or None,
            edge_type_map=edge_type_map or None,
        ))

        created = getattr(result, 'episodes', None) or []
        return [uid for uid in (getattr(ep, 'uuid', None) for ep in created) if uid]

    # ---------- 검색/조회 ----------

    def search(
        self,
        graph_id: str,
        query: str,
        limit: int = 10,
        scope: str = "edges",
        reranker: Optional[str] = None,
    ) -> GraphSearchResult:
        from graphiti_core.search import search_config_recipes as recipes

        client = self._client()
        config = self._recipe(scope, reranker, recipes)
        config = config.model_copy(update={"limit": limit})

        results = self._runner.run(client.search_(
            query=query, config=config, group_ids=[graph_id],
        ))

        return GraphSearchResult(
            nodes=[self._to_node(n) for n in (getattr(results, 'nodes', None) or [])],
            edges=[self._to_edge(e) for e in (getattr(results, 'edges', None) or [])],
        )

    @staticmethod
    def _recipe(scope: str, reranker: Optional[str], recipes: Any) -> Any:
        """Zep의 scope/reranker를 Graphiti 검색 레시피로 옮긴다.

        cross_encoder는 기본적으로 LLM 리랭킹이라 로컬에서는 매우 느리다.
        ``GRAPH_CROSS_ENCODER=true`` 로 명시했을 때만 사용하고,
        그 외에는 RRF로 대체한다.
        """
        want_cross = (reranker == "cross_encoder"
                      and _env("GRAPH_CROSS_ENCODER", "false").lower()
                      in ("1", "true", "yes", "on"))

        if scope == "nodes":
            return (recipes.NODE_HYBRID_SEARCH_CROSS_ENCODER if want_cross
                    else recipes.NODE_HYBRID_SEARCH_RRF)
        return (recipes.EDGE_HYBRID_SEARCH_CROSS_ENCODER if want_cross
                else recipes.EDGE_HYBRID_SEARCH_RRF)

    def get_node(self, node_uuid: str) -> Optional[GraphNode]:
        from graphiti_core.nodes import EntityNode

        client = self._client()
        try:
            raw = self._runner.run(EntityNode.get_by_uuid(client.driver, node_uuid))
        except Exception:
            # Graphiti는 없는 uuid에 대해 예외를 던진다.
            return None
        return self._to_node(raw) if raw else None

    def list_nodes(self, graph_id: str, max_items: int = 2000) -> List[GraphNode]:
        from graphiti_core.nodes import EntityNode

        client = self._client()
        nodes = self._runner.run(EntityNode.get_by_group_ids(
            client.driver, group_ids=[graph_id], limit=max_items,
        ))
        return [self._to_node(n) for n in (nodes or [])]

    def list_edges(self, graph_id: str, max_items: int = 5000) -> List[GraphEdge]:
        from graphiti_core.edges import EntityEdge

        client = self._client()
        edges = self._runner.run(EntityEdge.get_by_group_ids(
            client.driver, group_ids=[graph_id], limit=max_items,
        ))
        return [self._to_edge(e) for e in (edges or [])]

    # ---------- 변환 ----------

    @staticmethod
    def _iso(value: Any) -> Optional[str]:
        if value is None:
            return None
        if isinstance(value, datetime):
            return value.isoformat()
        return str(value)

    @classmethod
    def _to_node(cls, raw: Any) -> GraphNode:
        return GraphNode(
            uuid=getattr(raw, 'uuid', '') or '',
            name=getattr(raw, 'name', '') or '',
            labels=list(getattr(raw, 'labels', None) or []),
            summary=getattr(raw, 'summary', '') or '',
            attributes=dict(getattr(raw, 'attributes', None) or {}),
            created_at=cls._iso(getattr(raw, 'created_at', None)),
        )

    @classmethod
    def _to_edge(cls, raw: Any) -> GraphEdge:
        return GraphEdge(
            uuid=getattr(raw, 'uuid', '') or '',
            name=getattr(raw, 'name', '') or '',
            fact=getattr(raw, 'fact', '') or '',
            source_node_uuid=getattr(raw, 'source_node_uuid', '') or '',
            target_node_uuid=getattr(raw, 'target_node_uuid', '') or '',
            fact_type=getattr(raw, 'name', None),
            created_at=cls._iso(getattr(raw, 'created_at', None)),
            valid_at=cls._iso(getattr(raw, 'valid_at', None)),
            invalid_at=cls._iso(getattr(raw, 'invalid_at', None)),
            expired_at=cls._iso(getattr(raw, 'expired_at', None)),
            episodes=list(getattr(raw, 'episodes', None) or []),
            attributes=dict(getattr(raw, 'attributes', None) or {}),
        )

    # ---------- 정리 ----------

    def close(self) -> None:
        if self._graphiti is not None:
            try:
                self._runner.run(self._graphiti.close(), timeout=10)
            except Exception as e:
                logger.warning(f"Graphiti 종료 중 오류: {e}")
            self._graphiti = None
        self._runner.close()
