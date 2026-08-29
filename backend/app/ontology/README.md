# 시장 온톨로지 v1

이 디렉터리는 FINVERSE 원천 스키마와 시뮬레이션 사이의 표준 계약을 정의한다. 실제 DB 테이블을 변경하지 않으며, 원천 레코드는 immutable로 보존한다.

## 원칙

- `market_ontology_v1.json`이 기계 판독 가능한 계약서다.
- 원천 데이터의 `source`와 `source_record_id`를 항상 보존한다.
- 이벤트는 `published_at`과 `available_at`을 기준으로 point-in-time 조회한다. `effective_at`은 시장 효과가 시작되는 시점이며 공개 시점과 다를 수 있다.
- 모든 금액은 KRW, 수량은 주식 수, 시간은 Asia/Seoul로 정규화한다.
- 관측 데이터(`PriceObservation`, `InvestorFlow`)와 시나리오 데이터(`MarketEvent`, `Scenario`)를 구분한다.
- 불확실한 매핑은 조용히 대체하지 않고 `quality_status=provisional|missing|conflict`로 표시한다.

## FINVERSE 매핑 초안

| FINVERSE 원천 | 표준 엔터티 | 우선 확인할 키 |
|---|---|---|
| `market.security` | `Security`, `Issuer`, `Market` | ticker, market, source |
| `lake.records:market_price_daily` | `PriceObservation` | ticker, bas_dd, source |
| `market.index_daily` 또는 lake index record | `IndexObservation` | index code, bas_dd |
| `lake.records:market_investor_flow_daily` | `InvestorFlow` | target_type, target, investor, bas_dd |
| `market.foreign_holding_daily` | `ForeignHolding` | ticker, trade_date |
| `events.news` | `SourceDocument`, `MarketEvent` | url, published_at, tickers |
| DART API 적재분 | `SourceDocument`, `MarketEvent` | corp_code, report receipt number |
| 경제 관측 레코드 | `MacroObservation` | series_code, observation date |
| YouTube/Reddit/X 집계 | `SocialSignal` | platform, security_id, session_id |

## 현재 구현과의 차이

기존 `FinverseMarketData`는 가격·종목 수급·KOSPI 시장 수급·뉴스를 조회한다. 현재는 반환 payload에 `ontology_snapshot`을 추가해 v1 엔터티로 변환한다. 종목 수급이 없을 때 시장 수급을 자동으로 종목 수급처럼 사용하지 않고 `scope`와 `quality_status`로 fallback 사유를 전달한다. 시가총액과 상장주식수도 가격 관측값에 보존한다. 다음 단계에서 KOSPI/업종 기준선, 외국인 보유, 거시 맥락을 같은 스냅샷에 추가한다.

## DB 반영 전 완료 조건

1. 삼성전자(`005930`)에 대한 종목·가격·수급·외국인 보유 연결 리포트가 생성된다.
2. 뉴스·공시의 `available_at` 누출 테스트가 통과한다.
3. 중복·단위·시간대·음수/0 가격 등 품질 검사가 통과한다.
4. 온톨로지 버전과 매핑 규칙이 고정된 뒤에만 실제 DB용 view/migration을 만든다.

성능 개선용 인덱스 초안은 `backend/migrations/001_market_ontology_indexes.sql`에 있다. 애플리케이션이 자동 실행하지 않으며, FINVERSE 운영 담당자가 실행계획과 디스크 비용을 검토한 후 적용한다.

`market_context.py`는 지수 수익률·외국인 보유 변화·동일 시계열 거시 변화·소셜 감성을 제한된 범위로 표준화해 가격 구성요소로 만든다. 초기 계수는 `CONTEXT_IMPACT_COEFFICIENTS`에 공개되어 있으며, 과거 사건 벤치마크 이후 보정해야 한다. 데이터가 없는 날짜는 0으로 기여하되 `availability`에는 누락으로 남는다.

## 자산 확장 상태

현재 카탈로그에서 연결된 자산은 보통주·우선주와 시장/업종 지수다. 채권, 선물, 옵션, ETF/ETN 전용 테이블이나 레코드 타입은 확인되지 않았으므로 `asset_support`에 `not_found_in_current_catalog`로 명시했다. 향후 원천이 추가되면 기존 `Security`를 억지로 재사용하지 않고 자산별 관측 엔터티와 결제·만기·증거금 필드를 별도 확장한다.
