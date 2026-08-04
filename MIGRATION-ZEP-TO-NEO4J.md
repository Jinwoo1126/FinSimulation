# Zep Cloud → Neo4j 마이그레이션 조사

조사일: 2026-08-02 · 대상: MiroFish-Ko 백엔드

## 요약

**Graphiti(graphiti-core) + Neo4j 조합을 권장한다.** Graphiti는 Zep이 공개한 오픈소스 코어로
Neo4j를 백엔드로 쓰며, 지금 코드가 의존하는 기능(시간 무효화, 엔티티 추출, 하이브리드 검색)을
그대로 제공한다. 생 Neo4j로 직접 구현하면 이 세 가지를 전부 새로 만들어야 한다.

교체해야 할 Zep API는 **6개뿐**이라 어댑터 한 겹으로 감쌀 수 있다. 다만 아래 "구조적 차이"
세 가지가 실제 작업량의 대부분을 차지한다.

## 현재 Zep 사용 현황

`zep_cloud`를 임포트하는 파일은 7개지만, 실제 API 호출은 4개 파일에 몰려 있다.

| 파일 | 줄 수 | 호출하는 Zep API |
|---|---|---|
| `services/graph_builder.py` | 499 | `graph.create`, `graph.set_ontology`, `graph.add_batch`, `graph.delete` |
| `services/zep_tools.py` | 1701 | `graph.search` |
| `services/oasis_profile_generator.py` | 1187 | `graph.search` |
| `services/zep_graph_memory_updater.py` | 543 | `graph.add` |
| `services/zep_entity_reader.py` | 438 | (타입만 사용) |
| `services/ontology_generator.py` | 390 | Zep 전용 Pydantic 코드 생성 |
| `utils/zep_paging.py` | 144 | 페이징 헬퍼 |

사용하는 시간 필드: `created_at`, `valid_at`, `invalid_at`, `expired_at`
(`panorama_search`의 `include_expired` 파라미터가 여기에 의존한다)

## API 대응표

| Zep Cloud | Graphiti | 비고 |
|---|---|---|
| `graph.create(graph_id, name, description)` | `group_id` 문자열 + `build_indices_and_constraints()` | Graphiti에 그래프 생성 개념이 없다. `group_id`는 단순 네임스페이스 |
| `graph.set_ontology(graph_ids, entities, edges)` | `add_episode(entity_types=[...], edge_types=[...])` | **호출마다 전달**한다. 서버에 저장되지 않으므로 앱이 보관했다가 매번 넘겨야 한다 |
| `graph.add(graph_id, ...)` | `add_episode(body, group_id, reference_time, source)` | |
| `graph.add_batch(graph_id, episodes)` | `add_episode_bulk(episodes, group_id, ...)` | |
| `graph.search(graph_id, query, limit, scope="edges")` | `search(query, group_id, limit)` | 팩트(엣지) 반환 |
| `graph.search(..., scope="nodes")` | `search_(query, group_id)` | 노드 검색 레시피 |
| `graph.delete(graph_id)` | `delete_group(group_id)` | |

## 환경 확인 결과

| 항목 | 요구 | 현재 | 판정 |
|---|---|---|---|
| Neo4j | 5.26+ | **5.26.26** (`hi-universe-neo4j`, bolt 7687) | 충족 |
| Python | 3.10+ | 3.11 | 충족 |
| LLM | OpenAI 호환 `/v1` | oMLX (11435) | 충족 |
| 임베딩 모델 | 필요 | `embeddinggemma:latest` (Ollama) | 확보 |

Graphiti는 OpenAI 호환 엔드포인트를 지원하므로 oMLX를 그대로 쓸 수 있다.

```python
from graphiti_core.llm_client.openai_generic_client import OpenAIGenericClient
from graphiti_core.llm_client.config import LLMConfig

llm = OpenAIGenericClient(config=LLMConfig(
    api_key="omlx", model="qwen3.6-35b-a3b-4bit-dwq",
    base_url="http://host.docker.internal:11435/v1"))
graphiti = Graphiti("bolt://host.docker.internal:7687", "neo4j", "<pw>", llm_client=llm)
```

## 구조적 차이 — 작업량의 대부분

### 1. 비동기 (가장 큼)

Graphiti API는 전부 `async`인데 현재 코드는 **동기 일색**이다
(`zep_tools.py`, `graph_builder.py`의 `async def` 개수: 0).

선택지:
- **(권장) 어댑터에서 `asyncio.run()`으로 감싼다.** 호출부를 바꾸지 않아도 되지만,
  요청마다 이벤트 루프를 새로 만들어 배치 처리 효율이 떨어진다.
- 전용 이벤트 루프를 백그라운드 스레드로 두고 `run_coroutine_threadsafe` 사용.
  효율은 낫지만 수명 관리가 필요하다.
- Flask를 async 지원으로 바꾼다. 범위가 커진다.

### 2. 엔티티 추출이 로컬 LLM 부담으로 넘어온다

Zep에서는 서버가 하던 일이다. Graphiti는 **에피소드마다 LLM을 호출해** 엔티티/엣지를
추출하고 임베딩을 만든다. 그래프 구축 시간이 크게 늘어날 수 있다.

측정된 로컬 성능(oMLX, qwen3.6 4bit-DWQ): 45~88 tok/s, 동시 4건 continuous batching.
문서 청크 수에 비례해 LLM 호출이 발생하므로, **그래프 구축 단계의 소요 시간을 반드시
사전 측정**해야 한다. 필요하면 추출용으로 더 작고 빠른 모델을 별도 지정할 수 있다.

### 3. 온톨로지가 영속되지 않는다

Zep은 그래프에 온톨로지를 저장하지만 Graphiti는 호출 인자로 받는다.
`ontology_generator.py`가 지금 `zep_cloud.external_clients.ontology`의
`EntityModel`/`EntityText`/`EdgeModel`을 참조하는 코드를 생성하는데,
**순수 Pydantic 모델을 생성하도록 고쳐야** 한다. 생성한 모델은 프로젝트에 저장해두고
`add_episode` / `search` 시점에 다시 넘긴다.

## 권장 진행 순서

1. **어댑터 인터페이스 추출** — `graph_backend.py`에 `create/add/add_batch/search/set_ontology/delete`
   6개 메서드를 정의하고, 기존 Zep 구현을 그 뒤로 옮긴다. *이 단계에서 동작 변화 없음.*
2. **Graphiti 구현 추가** — 같은 인터페이스의 Neo4j 백엔드를 만든다. `.env`로 전환 가능하게 한다.
3. **온톨로지 생성기 수정** — 순수 Pydantic 모델을 내도록 변경.
4. **검색 결과 정규화** — Zep과 Graphiti의 반환 스키마 차이를 어댑터에서 흡수한다
   (특히 `valid_at`/`invalid_at`/`expired_at` 매핑과 `include_expired` 필터).
5. **성능 측정** — 그래프 구축 소요 시간을 Zep 대비 비교하고, 필요하면 추출 모델을 조정한다.
6. **Zep 코드 제거** — 두 백엔드를 병행 검증한 뒤 정리한다.

1~2단계까지 하면 언제든 되돌릴 수 있으므로, 여기서 한 번 끊어 검증하는 것을 권한다.

## 리스크

| 리스크 | 영향 | 완화 |
|---|---|---|
| 그래프 구축이 크게 느려짐 | 높음 | 5단계에서 조기 측정. 추출 전용 경량 모델 검토 |
| 검색 품질 차이 | 중간 | Zep은 자체 리랭킹을 한다. 동일 질의로 A/B 비교 필요 |
| 시간 무효화 동작 차이 | 중간 | `include_expired` 경로를 별도 테스트 |
| Neo4j 인스턴스 공유 | 낮음 | `hi-universe-neo4j`는 다른 프로젝트용. 전용 컨테이너 분리 권장 |

## 라이선스 (별건이지만 중요)

MiroFish는 **AGPL-3.0**이다. 이 코어를 활용해 만든 프로그램도 파생 저작물이 되며,
**네트워크 서비스로 제공하는 경우에도 사용자에게 소스를 제공할 의무**가 생긴다(AGPL 13조).
사내용·개인용이면 문제되지 않지만, 외부에 서비스할 계획이라면 사전에 확인이 필요하다.
