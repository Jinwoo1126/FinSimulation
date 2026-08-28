<div align="center">

# FinSimulation

<em>금융 시나리오 멀티 에이전트 시뮬레이션 엔진</em>

<sub>
  <a href="https://github.com/666ghj/MiroFish">MiroFish</a> 기반 파생 프로젝트 ·
  <a href="./LICENSE">AGPL-3.0</a>
</sub>

</div>

## 이 프로젝트에 대해

**FinSimulation**은 [MiroFish](https://github.com/666ghj/MiroFish)를 기반으로,
금융 시나리오 분석에 맞춰 개조한 파생 프로젝트입니다.
원본의 멀티 에이전트 시뮬레이션 엔진을 그대로 활용하되 다음을 바꿨습니다.

- **완전 로컬 실행** — 지식 그래프 저장소를 어댑터로 분리해 Zep Cloud 대신
  Neo4j(Graphiti)로 돌릴 수 있습니다. 외부 API 키 없이 동작합니다.
- **로컬 추론 서버 대응** — oMLX/Ollama 등 OpenAI 호환 서버에서 안정적으로
  돌도록 커넥션·추론 모델(thinking)·도구 호출 처리를 보완했습니다.

자세한 배경은 [MIGRATION-ZEP-TO-NEO4J.md](./MIGRATION-ZEP-TO-NEO4J.md)를 참고하세요.

## 개요

**FinSimulation**은 MiroFish의 멀티 에이전트 기술로 구동되는 차세대 AI 예측 엔진입니다. 속보, 정책 초안, 금융 신호 같은 현실 세계의 시드 정보를 추출해 고충실도의 병렬 디지털 세계를 자동으로 구성합니다. 이 공간에서는 독립적인 성격, 장기 기억, 행동 로직을 갖춘 수천 개의 지능형 에이전트가 자유롭게 상호작용하며 사회적으로 진화합니다. 사용자는 "신의 시점"에서 변수를 동적으로 주입해 미래의 전개를 정밀하게 추론할 수 있습니다. **디지털 샌드박스에서 미래를 미리 리허설하고, 수많은 시뮬레이션 끝에 더 나은 의사결정을 내릴 수 있습니다.**

> 사용자가 할 일은 단 두 가지입니다: 시드 자료(데이터 분석 보고서 또는 흥미로운 소설 스토리)를 업로드하고, 자연어로 예측 요구사항을 설명하세요.</br>
> MiroFish가 반환하는 결과: 상세한 예측 리포트와 깊이 있게 상호작용 가능한 고충실도 디지털 세계

### 우리의 비전

MiroFish는 현실을 비추는 군집 지능 미러를 만드는 것을 목표로 합니다. 개인 간 상호작용에서 촉발되는 집단적 창발을 포착해, 기존 예측 방식의 한계를 넘어섭니다.

- **거시적 관점**: 의사결정자를 위한 리허설 실험실로서, 정책과 PR 전략을 무위험으로 사전 검증할 수 있습니다.
- **미시적 관점**: 개인 사용자를 위한 창작 샌드박스로서, 소설 결말 추론부터 상상 시나리오 탐색까지 재미있고 가볍게 활용할 수 있습니다.

진지한 예측부터 놀이형 시뮬레이션까지, 모든 "만약"이 실제 결과를 볼 수 있도록 만들어 무엇이든 예측할 수 있게 합니다.

## 라이브 데모

온라인 데모 환경에서 저희가 준비한 인기 여론 이벤트 예측 시뮬레이션을 직접 체험해 보세요: [mirofish-live-demo](https://666ghj.github.io/mirofish-demo/)

## 스크린샷

<div align="center">
<table>
<tr>
<td><img src="./static/image/Screenshot/运行截图1.png" alt="Screenshot 1" width="100%"/></td>
<td><img src="./static/image/Screenshot/运行截图2.png" alt="Screenshot 2" width="100%"/></td>
</tr>
<tr>
<td><img src="./static/image/Screenshot/运行截图3.png" alt="Screenshot 3" width="100%"/></td>
<td><img src="./static/image/Screenshot/运行截图4.png" alt="Screenshot 4" width="100%"/></td>
</tr>
<tr>
<td><img src="./static/image/Screenshot/运行截图5.png" alt="Screenshot 5" width="100%"/></td>
<td><img src="./static/image/Screenshot/运行截图6.png" alt="Screenshot 6" width="100%"/></td>
</tr>
</table>
</div>

## 데모 영상

### 1. 우한대학교 여론 시뮬레이션 + MiroFish 프로젝트 소개

<div align="center">
<a href="https://www.bilibili.com/video/BV1VYBsBHEMY/" target="_blank"><img src="./static/image/武大模拟演示封面.png" alt="MiroFish Demo Video" width="75%"/></a>

이미지를 클릭하면 BettaFish가 생성한 "우한대학교 여론 보고서"를 기반으로 수행한 전체 예측 데모 영상을 볼 수 있습니다.
</div>

### 2. 홍루몽(紅樓夢) 미완 결말 시뮬레이션

<div align="center">
<a href="https://www.bilibili.com/video/BV1cPk3BBExq" target="_blank"><img src="./static/image/红楼梦模拟推演封面.jpg" alt="MiroFish Demo Video" width="75%"/></a>

이미지를 클릭하면 「홍루몽」 전 80회 분량 수십만 자 텍스트를 기반으로 MiroFish가 수행한 결말 심층 예측 영상을 볼 수 있습니다.
</div>

> **금융 예측**, **정치 뉴스 예측** 등 더 많은 예시가 곧 공개됩니다...

## 워크플로우

1. **그래프 구축**: 시드 추출 & 개인/집단 메모리 주입 & GraphRAG 구축
2. **환경 설정**: 엔터티 관계 추출 & 페르소나 생성 & 에이전트 설정 주입
3. **시뮬레이션**: 듀얼 플랫폼 병렬 시뮬레이션 & 예측 요구사항 자동 파싱 & 동적 시계열 메모리 업데이트
4. **리포트 생성**: 풍부한 도구 세트를 갖춘 ReportAgent로 시뮬레이션 후 환경과 심층 상호작용
5. **심화 상호작용**: 시뮬레이션 세계의 모든 에이전트와 대화 & ReportAgent와 상호작용

## 빠른 시작

## KOSPI 모의투자 API (초기 버전)

실제 KOSPI 일별 OHLCV와 투자자별 순매수 데이터를 입력으로 사용하되, 현금과
주문은 전부 가상으로 처리합니다. LLM이나 소셜 에이전트는 심리를 제안할 수
있지만 잔고·체결·손익은 결정론적 원장만 변경합니다.

게임 생성 시 거래일은 오래된 날짜부터 전달합니다. `investor_flow`의 금액
단위는 원이며 지원 그룹은 `retail`, `foreign`, `institution`, `pension`입니다.

```http
POST /api/paper-trading/games
Content-Type: application/json

{
  "ticker": "005930",
  "name": "삼성전자",
  "previous_close": 69000,
  "initial_cash": 100000000,
  "persona_counts": {
    "retail": 20,
    "foreign": 8,
    "institution": 8,
    "pension": 4
  },
  "market_days": [
    {
      "trade_date": "2026-08-20",
      "open": 70000,
      "high": 72000,
      "low": 69500,
      "close": 71500,
      "volume": 10000000,
      "trading_value": 710000000000,
      "investor_flow": {
        "retail": -20000000000,
        "foreign": 15000000000,
        "institution": 4000000000,
        "pension": 1000000000
      },
      "events": [{"title": "실적 전망 상향", "impact": 0.4}]
    }
  ]
}
```

사용자는 해당 거래일 진행 전에 주문을 제출하고 하루씩 진행합니다. 시장가
주문은 해당 거래일 시가에 설정된 슬리피지를 적용해 체결됩니다.

```http
POST /api/paper-trading/games/{game_id}/orders
{"side":"BUY","quantity":100}

POST /api/paper-trading/games/{game_id}/advance
GET  /api/paper-trading/games/{game_id}/portfolio
```

`fee_rate`, `sell_tax_rate`, `slippage_bps`는 게임 생성 시
변경할 수 있습니다. 기본값은 시뮬레이션 가정이며 실제 증권사 비용을
보장하지 않습니다.

### 정보 공개 시점

단일 종목 시나리오는 장전 의사결정 방식으로 동작합니다. 주문을 제출할 때는
시작일 이전 종가, 이전까지 완료된 거래일, 오전 9시 전에 공개된 이벤트와
Reddit/X 심리만 볼 수 있습니다. 당일 OHLCV·거래대금·투자자 수급은
`advance`가 끝난 뒤에만 결과로 공개됩니다.

```text
장전: 전일 종가 + 장전 이벤트 + 소셜 심리 → 사용자/페르소나 주문
장중: 시가 체결 + 시장 경로 계산
장후: OHLCV + 투자자 수급 + 종가 + 손익 공개
```

직접 시장 데이터를 넣어 게임을 만들 때도 첫 거래일의 시가를 대신 사용하지
않도록 `previous_close`를 반드시 전달해야 합니다. 주문에는 선택적으로
`rationale`(판단 근거)과 `confidence`(0~100)를 기록할 수 있습니다.

단일 종목 POC에서는 현재 또는 미래 거래일에 가상 시나리오 이벤트를 넣을 수
있습니다. `pre_open` 이벤트만 해당 거래일 주문 전에 공개되고 주문 심리에
반영됩니다. `after_close` 이벤트는 장 종료 결과에서 처음 공개됩니다.

```http
POST /api/paper-trading/games/{game_id}/events

{
  "trade_date":"2026-08-20",
  "title":"장전 실적 전망 상향",
  "description":"시나리오에서 가정한 이벤트",
  "impact":0.6,
  "reveal_phase":"pre_open"
}
```

### finverse PostgreSQL 자동 연동

`.env`에 읽기 전용 연결 주소를 설정하면 `market.security`,
`market.price_daily`, `market.investor_flow_daily`, `events.news` 뷰에서 KOSPI
게임 데이터를 자동 구성합니다. `foreign` 그룹은 외국 개인이 아니라 외국
기관 투자자를 의미하며, `institution`은 국내 기관을 의미합니다.

```env
FINVERSE_DATABASE_URL=postgresql://readonly_user:password@127.0.0.1:5432/finverse
```

```http
GET  /api/paper-trading/securities?q=삼성
GET  /api/paper-trading/market-data/005930?start=2026-01-01&end=2026-06-30
POST /api/paper-trading/games/from-finverse

{
  "ticker": "005930",
  "start_date": "2026-01-01",
  "end_date": "2026-06-30",
  "initial_cash": 100000000,
  "persona_counts": {"retail":20,"foreign":8,"institution":8,"pension":4}
}
```

프런트엔드의 `/paper-trading`에서 종목 검색부터 주문과 하루 진행까지 사용할
수 있습니다. 각 페르소나 역시 초기 현금과 보유수량, 평균매입가, 실현손익을
가지며 보유자산 범위 안에서만 거래합니다.

`GET /api/paper-trading/data-source/status`는 DB 연결, KOSPI 종목 수, 최신 가격일과
최신 수급일을 점검합니다. 게임 준비 과정에서는 다음 정제를 자동 수행합니다.

- KRX 가격 우선 선택과 동일 거래일 중복 제거
- `STOCK` 투자자 수급의 대소문자 안전 조회
- 종목별 순매수 수량을 해당 일 종가 기준 원화로 변환
- 비정상·결측 OHLCV 제외와 품질 경고
- 장후·주말 뉴스를 다음 거래일 장전 정보로 이동
- 동일 URL 뉴스 중복 제거
- 조회 기간 최대 366일 제한

### oMLX 일별 에이전트 라운드

모의투자 화면은 충분한 달력 기간에서 최근 30거래일을 선택하고
`llm_enabled: true`를 사용합니다. 이 모드에서
`하루 진행`을 누르면 oMLX가 당일 장전 공개 정보와 이전 거래일까지의 기록만
읽고 개인·외국 기관·국내 기관·연기금별 Reddit/X 게시물 8개를 생성합니다.
oMLX는 각 페르소나의 매수·매도·관망, 확신도, 자본 배분율과 근거를 직접
결정합니다. 현금·보유수량 검증과 체결은 재현 가능한 규칙 엔진이 담당합니다.
가격 충격은 고정 상한을 쓰지 않고 시뮬레이션 시작 전 종목 수익률의 RMS
변동성과 절대수익률 90백분위를 주문금액 불균형에 적용해 계산합니다.
oMLX 호출이 실패하면 해당 거래일은
진행하거나 저장하지 않고 API가 503을 반환합니다.

```json
{
  "ticker": "005930",
  "start_date": "2026-07-27",
  "end_date": "2026-08-26",
  "initial_cash": 100000000,
  "llm_enabled": true
}
```

### 이벤트 중심 시나리오 투자

기본 진입 화면은 `/scenario-trading`입니다. 고정 30일이나 실제 미래 종가를
재생하지 않고 다음 상태를 이벤트마다 반복합니다.

1. 다음 이벤트까지의 KOSPI 평일을 날짜별로 진행하며 oMLX 페르소나만 자율거래
2. 일정·루머·시장 기대 같은 선행 신호를 지정된 날짜부터 순차 공개
3. 이벤트 직전 사용자 사전 매수·매도·관망
4. 이벤트 공개와 oMLX 페르소나의 Reddit/X 반응 및 직접 주문
5. 생성된 가격 확인 후 사용자 사후 매수·매도·관망
6. 다음 날짜 구간 또는 교육 보고서

이벤트 사이 프롬프트에는 당일까지 공개된 선행 신호만 들어갑니다. 공개 후 제목과
확정 결과는 이벤트 날짜 전에는 oMLX에도 전달하지 않습니다. 사용자 주문은 이벤트
직전과 직후 단계에서만 허용됩니다. 현재 POC 캘린더는 주말을 제외하는 KOSPI 평일
캘린더이며, 거래소 임시휴장·공휴일의 자동 반영은 포함하지 않습니다.

```http
POST /api/paper-trading/scenarios
POST /api/paper-trading/scenarios/{game_id}/orders
POST /api/paper-trading/scenarios/{game_id}/advance-days
POST /api/paper-trading/scenarios/{game_id}/reveal
POST /api/paper-trading/scenarios/{game_id}/continue
GET  /api/paper-trading/scenarios/{game_id}/assessment
POST /api/paper-trading/scenarios/{game_id}/actions
GET  /api/paper-trading/scenario-jobs/{job_id}
```

시나리오 가격은 직전 시뮬레이션 가격에서 시작합니다. LLM 페르소나의 매수·매도
금액 불균형을 시뮬레이션 시작 전 실제 종목 수익률 분포의 10~90백분위에
매핑합니다. 실제 미래 OHLC는 사용하지 않으며 단일 분할·상한가 같은 극단치가
전체 경로를 지배하지 않도록 과거 분포의 중앙 80%를 사용합니다.

과거 수익률 분포는 중앙값을 제거해 주문 균형 시 예상 수익률이 정확히 0%가
되도록 합니다. 가격 변화는 수급, 그룹별 누적 심리, 이전 이벤트의 잔존 체제,
당일 이벤트 충격으로 분해됩니다. 개인·외국 기관·국내 기관·연기금은 서로 다른
심리 반감기를 가지며, 다음 이벤트가 같은 방향이면 기존 심리를 강화하고 반대
방향이면 상쇄하거나 반전시킵니다. 이벤트에는 방향·심각도·시장 예상 대비
놀라움·지속일이 포함되며, 최종 가격에는 KRX 호가단위와 ±30% 가격제한폭을
적용합니다.

화면의 이벤트 공개·자율거래·종합 보고서는 백그라운드 작업으로 실행됩니다.
`actions`에 `advance_days`, `reveal`, `continue`, `report` 중 하나를 보내면 즉시 작업 ID를
반환하고, 프런트엔드는 작업 상태와 진행률을 폴링합니다. 실패한 작업은 게임
단계를 변경하지 않으므로 같은 단계에서 다시 시도할 수 있습니다. 시나리오
종료 후 `report` 작업은 이벤트별 시장 반응, 사용자 사전·사후 판단, 강점,
위험 행동과 다음 훈련 원칙을 oMLX 종합 보고서로 생성합니다.

### Reddit/X 심리와 투자 성향 분석

Reddit과 X는 별도의 투자자 집단이 아니라 개인·외국 기관·국내 기관·연기금
페르소나가 정보를 소비하고 표현하는 채널입니다. OASIS나 외부 수집기가 만든
정규화된 감성 관측값을 현재 거래일에 등록하면 해당 채널을 사용하는
페르소나의 주문 점수에 제한적으로 반영됩니다.

```http
POST /api/paper-trading/games/{game_id}/social-signals

{
  "trade_date": "2026-08-20",
  "observations": [
    {"investor_group":"retail","platform":"reddit","sentiment":0.7,"engagement":120},
    {"investor_group":"foreign","platform":"x","sentiment":-0.3,"engagement":40}
  ]
}

GET /api/paper-trading/games/{game_id}/assessment
```

기존 OASIS 실행 로그를 바로 가져올 수도 있습니다. `agent_groups`는 OASIS
에이전트 ID를 시장 참여자 그룹에 매핑합니다. Twitter 로그는 X 채널로
정규화됩니다.

```http
POST /api/paper-trading/games/{game_id}/social-signals/from-oasis

{
  "simulation_id":"sim_example",
  "trade_date":"2026-08-20",
  "agent_groups":{"1":"retail","2":"foreign","3":"institution"}
}
```

게임 생성 시 `simulation_id`를 함께 전달하면 Reddit JSON과 X CSV 프로필을
사용자명 기준으로 합치고 투자자 그룹을 자동 분류합니다. 외국 기관은 해외
소재와 기관 직업 근거가 모두 있는 경우에만 분류하며, 외국 개인은 자동으로
외국 기관에 포함하지 않습니다. 근거가 부족하면 `unclassified`로 남깁니다.

```http
GET /api/paper-trading/oasis/{simulation_id}/classifications
PUT /api/paper-trading/games/{game_id}/oasis-classifications

{"overrides":{"12":"foreign","18":"institution"}}
```

뉴스 영향도는 방향을 명확히 나타내는 표현과 출처 신뢰도를 사용해 자동
산정하며 ±0.7로 제한합니다. 각 이벤트에는 `impact_confidence`,
`impact_duration_days`, `impact_reasons`가 함께 저장됩니다. 방향 근거가
부족한 기사는 중립으로 처리합니다.

성향 분석은 회전율, 현금 비중, 이벤트 거래 비율, 상승일 매수와 하락일 매도
패턴 등을 근거로 위험점수와 교육 항목을 제공합니다. 교육용 행동 분석이며
투자 권유나 금융상품 적합성 판정이 아닙니다.

### 옵션 1: 소스 코드 배포 (권장)

#### 사전 요구사항

| 도구 | 버전 | 설명 | 설치 확인 |
|------|---------|-------------|-------------------|
| **Node.js** | 18+ | 프런트엔드 런타임( npm 포함) | `node -v` |
| **Python** | 3.11, 3.12 | 백엔드 런타임 | `python --version` |
| **uv** | 최신 | Python 패키지 매니저 | `uv --version` |

#### 1. 환경 변수 설정

```bash
# 예시 설정 파일 복사
cp .env.example .env

# .env 파일을 열어 필요한 API 키를 입력
```

**필수 환경 변수:**

```env
# LLM API 설정 (OpenAI SDK 형식을 따르는 LLM API 지원)
# 권장: BaiLian 플랫폼의 Alibaba Qwen-plus 모델: https://bailian.console.aliyun.com/
# 비용 소모가 큰 편이므로 처음에는 40라운드 미만으로 시뮬레이션 권장
LLM_API_KEY=your_api_key
LLM_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
LLM_MODEL_NAME=qwen-plus

# Zep Cloud 설정
# 월 무료 할당량으로도 기본 사용 가능: https://app.getzep.com/
ZEP_API_KEY=your_zep_api_key
```

#### 2. 의존성 설치

```bash
# 전체 의존성 원클릭 설치 (루트 + 프런트엔드 + 백엔드)
npm run setup:all
```

또는 단계별 설치:

```bash
# Node 의존성 설치 (루트 + 프런트엔드)
npm run setup

# Python 의존성 설치 (백엔드, 가상환경 자동 생성)
npm run setup:backend
```

#### 3. 서비스 시작

```bash
# 프런트엔드와 백엔드를 함께 시작 (프로젝트 루트에서 실행)
npm run dev
```

**서비스 URL:**
- 프런트엔드: `http://localhost:3000`
- 백엔드 API: `http://localhost:5001`

**개별 실행:**

```bash
npm run backend   # 백엔드만 실행
npm run frontend  # 프런트엔드만 실행
```

### 옵션 2: Docker 배포

```bash
# 1. 환경 변수 설정 (소스 코드 배포와 동일)
cp .env.example .env

# 2. 이미지 풀 후 실행
docker compose up -d
```

기본적으로 루트 디렉터리의 `.env`를 읽고, `3000(프런트엔드) / 5001(백엔드)` 포트를 매핑합니다.

> 빠른 이미지 풀을 위한 미러 주소가 `docker-compose.yml` 주석에 제공되어 있으니 필요 시 교체해 사용하세요.

## 대화에 참여하기

<div align="center">
<img src="./static/image/QQ群.png" alt="QQ Group" width="60%"/>
</div>

&nbsp;

MiroFish 팀은 정규직/인턴 포지션을 모집 중입니다. 멀티 에이전트 시뮬레이션과 LLM 응용에 관심이 있다면 이력서를 보내주세요: **mirofish@shanda.com**

## 감사의 글

**MiroFish는 Shanda Group의 전략적 지원과 인큐베이팅을 받았습니다!**

MiroFish의 시뮬레이션 엔진은 **[OASIS (Open Agent Social Interaction Simulations)](https://github.com/camel-ai/oasis)** 기반으로 동작합니다. 오픈소스에 기여해 주신 CAMEL-AI 팀에 진심으로 감사드립니다.

## 프로젝트 통계

<a href="https://www.star-history.com/#666ghj/MiroFish&type=date&legend=top-left">
 <picture>
   <source media="(prefers-color-scheme: dark)" srcset="https://api.star-history.com/svg?repos=666ghj/MiroFish&type=date&theme=dark&legend=top-left" />
   <source media="(prefers-color-scheme: light)" srcset="https://api.star-history.com/svg?repos=666ghj/MiroFish&type=date&legend=top-left" />
   <img alt="Star History Chart" src="https://api.star-history.com/svg?repos=666ghj/MiroFish&type=date&legend=top-left" />
 </picture>
</a>
