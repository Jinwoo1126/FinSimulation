<template>
  <div class="paper-page">
    <header class="topbar">
      <router-link to="/" class="brand">FIN<span>SIM</span></router-link>
      <div class="market-pill"><i></i> KOSPI PAPER MARKET</div>
      <button v-if="game" class="ghost" @click="resetView">새 게임</button>
    </header>

    <main v-if="!game" class="setup-shell">
      <section class="setup-copy">
        <p class="kicker">PAPER TRADING LAB</p>
        <h1>시장을 읽고,<br><em>하루씩 투자하세요.</em></h1>
        <p class="lead">finverse의 실제 KOSPI 가격·수급 데이터 위에서 개인, 외국인, 기관, 연기금 페르소나와 함께 가상자금으로 투자합니다.</p>
        <div class="principles"><span>실계좌 연결 없음</span><span>기본자금 1억 원</span><span>하루 단위 진행</span></div>
      </section>

      <form class="setup-card" @submit.prevent="createGame">
        <div class="form-head"><div><small>NEW SIMULATION</small><h2>게임 설정</h2></div><span>01</span></div>
        <label>종목 검색</label>
        <div class="search-row"><input v-model.trim="query" placeholder="종목명 또는 6자리 코드" @input="searchSecurities"><button type="button" @click="searchSecurities">검색</button></div>
        <div v-if="securities.length" class="results">
          <button v-for="item in securities" :key="item.ticker" type="button" :class="{ selected: selected?.ticker === item.ticker }" @click="selected = item">
            <strong>{{ item.name }}</strong><span>{{ item.ticker }}</span>
          </button>
        </div>
        <p v-else-if="searched" class="empty">검색 결과가 없습니다.</p>

        <div class="two-col"><div><label>과거 데이터 시작일 <small>(변동성 보정)</small></label><input v-model="form.start_date" type="date" required></div><div><label>종료일 <small>(최근 30거래일 플레이)</small></label><input v-model="form.end_date" type="date" required></div></div>
        <label>초기 자본</label><div class="money-input"><input v-model.number="form.initial_cash" type="number" min="1000000" step="1000000" required><span>원</span></div>
        <label>OASIS 시뮬레이션 ID <small>(선택)</small></label><input v-model.trim="form.simulation_id" class="full-input" placeholder="sim_...">
        <label class="llm-toggle"><input v-model="form.llm_enabled" type="checkbox"><span><strong>oMLX 일별 에이전트 라운드</strong><small>하루마다 Reddit/X 게시물과 시장 참여자 심리를 생성합니다.</small></span></label>

        <label>시장 참여자</label>
        <div class="persona-inputs"><div v-for="(label, key) in groupLabels" :key="key"><span>{{ label }}</span><input v-model.number="form.persona_counts[key]" type="number" min="0" max="500"></div></div>
        <p v-if="error" class="error">{{ error }}</p>
        <button class="primary" :disabled="loading || !selected">{{ loading ? '데이터를 준비하는 중...' : 'KOSPI 모의투자 시작' }}</button>
        <p class="hint" :class="{connected:dataStatus?.connected}">{{ dataStatus?.connected ? `finverse 연결됨 · ${dataStatus.database}` : 'finverse PostgreSQL 연결이 필요합니다.' }}</p>
      </form>
    </main>

    <main v-else class="dashboard">
      <section class="market-head">
        <div><p>{{ game.market }} · {{ game.ticker }}</p><h1>{{ game.name }}</h1><span>{{ game.current_day?.trade_date || '시뮬레이션 완료' }} · DAY {{ Math.min(game.current_day_index + 1, game.total_days) }}/{{ game.total_days }}</span></div>
        <div class="price"><small>평가 가격</small><strong>{{ won(game.portfolio.mark_price) }}</strong><b :class="tone(game.portfolio.total_return_pct)">{{ signed(game.portfolio.total_return_pct) }}%</b></div>
      </section>

      <section class="metric-grid">
        <article><span>총 자산</span><strong>{{ won(game.portfolio.equity) }}</strong></article>
        <article><span>가용 현금</span><strong>{{ won(game.portfolio.cash) }}</strong></article>
        <article><span>보유 수량</span><strong>{{ number(game.portfolio.quantity) }}주</strong></article>
        <article><span>총 수익률</span><strong :class="tone(game.portfolio.total_return_pct)">{{ signed(game.portfolio.total_return_pct) }}%</strong></article>
      </section>
      <section v-if="game.oasis_classification" class="classification-bar panel"><div><small>OASIS AUTO CLASSIFICATION</small><strong v-for="(count,key) in game.oasis_classification.counts" :key="key">{{ groupLabels[key] || '미분류' }} {{ count }}</strong></div><div v-if="unclassified.length" class="unclassified"><span>미분류 {{ unclassified.length }}명</span><select v-model="overrideGroup"><option value="retail">개인</option><option value="foreign">외국 기관</option><option value="institution">국내 기관</option><option value="pension">연기금</option></select><button @click="applyFirstOverride">첫 미분류 수정</button></div></section>

      <div class="content-grid">
        <section class="chart-card panel">
          <div class="panel-head"><div><small>SIMULATED CLOSE</small><h2>가격 경로</h2></div><span>{{ game.daily_results.length }} 거래일</span></div>
          <svg class="chart" viewBox="0 0 760 300" preserveAspectRatio="none">
            <defs><linearGradient id="area" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#4870e8" stop-opacity=".35"/><stop offset="1" stop-color="#4870e8" stop-opacity="0"/></linearGradient></defs>
            <line v-for="y in [55,115,175,235]" :key="y" x1="0" :y1="y" x2="760" :y2="y" stroke="#e9edf5" />
            <polygon v-if="chartPoints" :points="`0,280 ${chartPoints} 760,280`" fill="url(#area)"/>
            <polyline v-if="chartPoints" :points="chartPoints" fill="none" stroke="#3156d3" stroke-width="4" vector-effect="non-scaling-stroke"/>
          </svg>
          <div v-if="!game.daily_results.length" class="chart-empty">주문을 제출하고 하루를 진행하면 차트가 시작됩니다.</div>
          <div class="chart-footer"><span>{{ game.daily_results[0]?.trade_date || '-' }}</span><span>{{ lastResult?.trade_date || '-' }}</span></div>
        </section>

        <aside class="order-card panel">
          <div class="tabs"><button :class="{active: order.side==='BUY'}" @click="order.side='BUY'">매수</button><button :class="{active: order.side==='SELL', sell:true}" @click="order.side='SELL'">매도</button></div>
          <label>주문 수량</label><div class="qty"><input v-model.number="order.quantity" type="number" min="1"><span>주</span></div>
          <div class="estimate"><span>예상 기준가</span><b>{{ won(game.current_day?.open || game.portfolio.mark_price) }}</b></div>
          <div class="quick"><button v-for="q in [1,10,50,100]" :key="q" @click="order.quantity=q">{{ q }}주</button></div>
          <label>판단 근거 <small>(선택)</small></label><textarea v-model="order.rationale" maxlength="500" placeholder="왜 이 주문을 선택했나요?"></textarea>
          <label>확신도 <b>{{ order.confidence }}</b></label><input v-model.number="order.confidence" class="confidence" type="range" min="0" max="100">
          <p v-if="error" class="error">{{ error }}</p>
          <button class="primary" :disabled="loading || game.status==='completed'" @click="placeOrder">{{ order.side==='BUY' ? '매수 주문 제출' : '매도 주문 제출' }}</button>
          <button class="advance" :disabled="loading || game.status==='completed'" @click="advance">{{ loading ? (game.settings?.llm_enabled ? 'oMLX 에이전트 분석 중...' : '계산 중...') : '하루 진행 →' }}</button>
          <p v-if="game.pending_orders.length" class="pending">대기 주문 {{ game.pending_orders.length }}건</p>
        </aside>
      </div>

      <section class="lower-grid">
        <article class="panel flows"><div class="panel-head"><div><small>AGENT FLOW</small><h2>시장 참여자 행동</h2></div></div>
          <div v-if="lastResult" class="flow-list"><div v-for="(value,key) in lastResult.persona_groups" :key="key"><strong>{{ groupLabels[key] }}<small v-if="lastResult.social_signals?.[key]?.mentions"> Reddit/X {{ lastResult.social_signals[key].sentiment >= 0 ? '+' : '' }}{{ lastResult.social_signals[key].sentiment }}</small></strong><span class="buy">매수 {{ value.buy_count }}</span><span class="sell">매도 {{ value.sell_count }}</span><span>관망 {{ value.hold_count }}</span><b :class="tone(value.buy_notional-value.sell_notional)">{{ signedWon(value.buy_notional-value.sell_notional) }}</b></div></div>
          <p v-if="lastResult?.price_impact_model" class="impact-audit">과거 일변동 RMS {{ lastResult.price_impact_model.daily_rms_pct }}% · 과거 90% 변동범위 ±{{ lastResult.price_impact_model.absolute_return_p90_pct }}% · 주문 불균형 {{ signed(lastResult.price_impact_model.order_imbalance * 100) }}% · 당일 주문 충격 {{ signed(lastResult.price_impact_pct) }}%</p>
          <p v-else class="empty">첫 거래일 진행 후 참여자별 행동이 표시됩니다.</p>
        </article>
        <article class="panel events"><div class="panel-head"><div><small>DAILY CONTEXT</small><h2>오늘의 이벤트</h2></div></div>
          <div v-if="game.current_day?.events?.length"><a v-for="(event,i) in game.current_day.events" :key="i" :href="event.url" target="_blank"><span>{{ event.publisher || 'MARKET' }}</span><strong>{{ event.title }}</strong></a></div>
          <p v-else class="empty">등록된 이벤트가 없습니다.</p>
          <div v-if="game.status!=='completed'" class="event-form"><input v-model="scenario.title" maxlength="200" placeholder="장전 시나리오 이벤트"><select v-model.number="scenario.impact"><option :value="-.7">강한 악재</option><option :value="-.3">약한 악재</option><option :value="0">중립</option><option :value=".3">약한 호재</option><option :value=".7">강한 호재</option></select><button @click="addEvent">현재 거래일에 추가</button></div>
        </article>
      </section>
      <section v-if="lastResult?.llm_market_round" class="panel social-round">
        <div class="panel-head"><div><small>OMLX SOCIAL ROUND · {{ lastResult.trade_date }}</small><h2>Reddit / X 에이전트 반응</h2></div><span>장전 정보만 사용</span></div>
        <p class="market-summary">{{ lastResult.llm_market_round.market_summary }}</p>
        <div class="social-grid"><article v-for="(post,i) in lastResult.llm_market_round.observations" :key="i"><header><b>{{ post.platform === 'reddit' ? 'Reddit' : 'X' }}</b><span>{{ groupLabels[post.investor_group] }}</span><em :class="tone(post.sentiment)">{{ signed(post.sentiment) }}</em></header><p>{{ post.content }}</p><small>{{ post.rationale }}</small></article></div>
        <div v-if="lastResult.llm_market_round.risk_flags?.length" class="risk-flags"><b>반대 시나리오</b><span v-for="flag in lastResult.llm_market_round.risk_flags" :key="flag">{{ flag }}</span></div>
        <div class="llm-orders"><h3>oMLX 페르소나 주문</h3><div><article v-for="item in lastResult.persona_orders" :key="item.persona_id"><header><b>{{ groupLabels[item.group] }}</b><span>{{ item.strategy }}</span><em :class="item.side.toLowerCase()">{{ item.side }}</em></header><p>{{ item.rationale || '관망 또는 규칙 기반 결정' }}</p><small>{{ item.quantity }}주 · {{ won(item.notional) }} · {{ item.decision_source === 'llm' ? 'oMLX 결정' : '규칙 결정' }}</small></article></div></div>
      </section>
      <section class="panel assessment">
        <div class="panel-head"><div><small>LEARNING REPORT</small><h2>나의 투자 성향</h2></div><button @click="loadAssessment">분석 새로고침</button></div>
        <div v-if="assessment" class="assessment-body"><div class="score"><strong>{{ assessment.risk_score }}</strong><span>/ 100 위험 점수</span><b>{{ assessment.style }}</b></div><div class="findings"><p v-for="item in assessment.findings" :key="item">{{ item }}</p><p v-if="!assessment.findings.length">거래가 더 쌓이면 행동 특징이 표시됩니다.</p></div><div class="lessons"><article v-for="lesson in assessment.lessons" :key="lesson.topic"><span>{{ lesson.topic }}</span><p>{{ lesson.message }}</p></article></div></div>
        <p v-else class="empty">거래 후 분석을 실행하면 투자 습관과 교육 내용을 확인할 수 있습니다.</p>
      </section>
    </main>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { addScenarioEvent, advancePaperGame, createPaperGameFromFinverse, getInvestorAssessment, getPaperDataSourceStatus, getPaperGame, searchKospiSecurities, submitPaperOrder, updateGameOasisClassifications } from '../api/paperTrading'

const route=useRoute(), router=useRouter(); const game=ref(null), assessment=ref(null), dataStatus=ref(null), overrideGroup=ref('retail'), loading=ref(false), error=ref(''), query=ref(''), securities=ref([]), selected=ref(null), searched=ref(false)
const groupLabels={retail:'개인',foreign:'외국 기관',institution:'국내 기관',pension:'연기금'}
const now=new Date(), ago=new Date(now); ago.setDate(ago.getDate()-240)
const iso=d=>d.toISOString().slice(0,10)
const form=reactive({start_date:iso(ago),end_date:iso(now),trading_day_limit:30,initial_cash:100000000,simulation_id:'',llm_enabled:true,persona_counts:{retail:20,foreign:8,institution:8,pension:4}})
const order=reactive({side:'BUY',quantity:10,rationale:'',confidence:50})
const scenario=reactive({title:'',impact:0})
const lastResult=computed(()=>game.value?.daily_results?.at(-1))
const unclassified=computed(()=>game.value?.oasis_classification?.classifications?.filter(row=>row.investor_group==='unclassified')||[])
const chartPoints=computed(()=>{const rows=game.value?.daily_results||[];if(!rows.length)return '';const values=rows.map(r=>r.simulated_close),min=Math.min(...values),max=Math.max(...values),range=Math.max(max-min,1);return values.map((v,i)=>`${rows.length===1?380:i/(rows.length-1)*760},${260-(v-min)/range*220}`).join(' ')})
const won=v=>`${number(Math.round(v||0))}원`, number=v=>new Intl.NumberFormat('ko-KR').format(v||0), signed=v=>`${Number(v||0)>=0?'+':''}${Number(v||0).toFixed(2)}`, signedWon=v=>`${v>=0?'+':''}${number(v)}원`, tone=v=>v>0?'positive':v<0?'negative':''
async function searchSecurities(){if(!query.value)return;error.value='';try{const r=await searchKospiSecurities(query.value);securities.value=r.data;searched.value=true}catch(e){error.value=e.message}}
async function createGame(){if(!selected.value)return;loading.value=true;error.value='';try{const r=await createPaperGameFromFinverse({...form,ticker:selected.value.ticker});game.value=r.data;router.replace(`/paper-trading/${r.data.game_id}`)}catch(e){error.value=e.message}finally{loading.value=false}}
async function loadGame(id){loading.value=true;try{const r=await getPaperGame(id);game.value=r.data}catch(e){error.value=e.message}finally{loading.value=false}}
async function placeOrder(){loading.value=true;error.value='';try{await submitPaperOrder(game.value.game_id,order.side,order.quantity,order.rationale,order.confidence);order.rationale='';await loadGame(game.value.game_id)}catch(e){error.value=e.message}finally{loading.value=false}}
async function advance(){loading.value=true;error.value='';try{const r=await advancePaperGame(game.value.game_id);game.value=r.game;await loadAssessment()}catch(e){error.value=e.message}finally{loading.value=false}}
async function loadAssessment(){if(!game.value)return;try{const r=await getInvestorAssessment(game.value.game_id);assessment.value=r.data}catch(e){error.value=e.message}}
async function addEvent(){if(!scenario.title.trim())return;loading.value=true;error.value='';try{await addScenarioEvent(game.value.game_id,{trade_date:game.value.current_day.trade_date,title:scenario.title,impact:scenario.impact,reveal_phase:'pre_open'});scenario.title='';await loadGame(game.value.game_id)}catch(e){error.value=e.message}finally{loading.value=false}}
async function applyFirstOverride(){const row=unclassified.value[0];if(!row)return;loading.value=true;try{const agentId=row.agent_ids.find(Boolean);await updateGameOasisClassifications(game.value.game_id,{[agentId]:overrideGroup.value});await loadGame(game.value.game_id)}catch(e){error.value=e.message}finally{loading.value=false}}
function resetView(){game.value=null;assessment.value=null;router.replace('/paper-trading')}
onMounted(async()=>{if(route.params.gameId){await loadGame(route.params.gameId);await loadAssessment()}else{try{const r=await getPaperDataSourceStatus();dataStatus.value=r.data}catch{dataStatus.value=null}}})
</script>

<style scoped>
:global(body){background:#f3f5f9}.paper-page{min-height:100vh;color:#172033;font-family:Inter,Pretendard,"Noto Sans KR",system-ui,sans-serif}.topbar{height:68px;padding:0 max(24px,calc((100vw - 1320px)/2));display:flex;align-items:center;border-bottom:1px solid #dfe4ee;background:#fff}.brand{font-size:20px;font-weight:900;color:#172033;text-decoration:none;letter-spacing:-.04em}.brand span{color:#3156d3}.market-pill{margin-left:28px;padding:7px 11px;border-radius:99px;background:#eef2ff;color:#3156d3;font-size:11px;font-weight:800;letter-spacing:.08em}.market-pill i{display:inline-block;width:7px;height:7px;margin-right:5px;border-radius:50%;background:#24a77b}.ghost{margin-left:auto;border:1px solid #d9dfeb;background:#fff;border-radius:9px;padding:9px 14px;font-weight:700}.setup-shell{width:min(1200px,calc(100% - 40px));margin:60px auto;display:grid;grid-template-columns:1fr 510px;gap:80px;align-items:center}.setup-copy .kicker{font-size:12px;font-weight:900;letter-spacing:.17em;color:#3156d3}.setup-copy h1{font-size:58px;line-height:1.12;letter-spacing:-.06em;margin:15px 0 22px}.setup-copy h1 em{font-style:normal;color:#3156d3}.lead{font-size:18px;line-height:1.8;color:#667086;max-width:570px}.principles{display:flex;gap:9px;margin-top:25px}.principles span{padding:7px 10px;border:1px solid #dce2ee;background:#fff;border-radius:99px;font-size:12px;font-weight:700}.setup-card,.panel{background:#fff;border:1px solid #dce2ee;border-radius:20px;box-shadow:0 12px 34px rgba(28,39,65,.07)}.setup-card{padding:28px}.form-head,.panel-head{display:flex;justify-content:space-between;align-items:start}.form-head small,.panel-head small{font-size:10px;font-weight:900;letter-spacing:.13em;color:#7f899d}.form-head h2,.panel-head h2{margin:3px 0 0}.form-head>span{font-size:38px;color:#e1e5ee;font-weight:900}label{display:block;margin:18px 0 7px;font-size:12px;font-weight:800}.search-row,.money-input,.qty{display:flex}.search-row input,.money-input input,.qty input,.two-col input{width:100%;border:1px solid #dce2ee;border-radius:10px;padding:12px;font:inherit}.search-row button{margin-left:7px;border:0;border-radius:10px;background:#172033;color:#fff;padding:0 18px}.results{max-height:150px;overflow:auto;margin-top:7px;border:1px solid #e1e5ee;border-radius:10px}.results button{display:flex;width:100%;justify-content:space-between;padding:10px 12px;border:0;border-bottom:1px solid #edf0f5;background:#fff}.results button.selected{background:#eef2ff;color:#3156d3}.two-col{display:grid;grid-template-columns:1fr 1fr;gap:12px}.money-input,.qty{position:relative}.money-input span,.qty span{position:absolute;right:13px;top:12px;color:#7b8497}.persona-inputs{display:grid;grid-template-columns:1fr 1fr;gap:8px}.persona-inputs div{display:flex;align-items:center;padding:9px 11px;border:1px solid #e0e5ee;border-radius:9px}.persona-inputs span{font-size:12px;font-weight:700}.persona-inputs input{margin-left:auto;width:58px;border:0;text-align:right;font:inherit}.primary,.advance{width:100%;border:0;border-radius:11px;padding:14px;font-weight:900;cursor:pointer}.primary{margin-top:20px;background:#3156d3;color:#fff}.advance{margin-top:9px;background:#172033;color:#fff}.primary:disabled,.advance:disabled{opacity:.45}.hint,.empty{margin:10px 0 0;color:#8a93a5;font-size:12px}.error{margin-top:12px;color:#c33939;font-size:13px}.dashboard{width:min(1320px,calc(100% - 40px));margin:30px auto 60px}.market-head{display:flex;justify-content:space-between;align-items:end;margin:20px 0}.market-head p{font-size:11px;letter-spacing:.1em;font-weight:900;color:#3156d3}.market-head h1{font-size:34px;margin:2px 0}.market-head span{font-size:13px;color:#7b8497}.price{text-align:right}.price small{display:block;color:#7b8497}.price strong{font-size:32px;margin-right:10px}.price b{font-size:14px}.positive{color:#d54545!important}.negative{color:#2861d7!important}.metric-grid{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin-bottom:14px}.metric-grid article{padding:18px 20px;background:#fff;border:1px solid #dce2ee;border-radius:14px}.metric-grid span{display:block;font-size:11px;color:#7b8497}.metric-grid strong{display:block;margin-top:6px;font-size:20px}.content-grid{display:grid;grid-template-columns:1fr 320px;gap:14px}.panel{padding:22px}.panel-head>span{font-size:12px;color:#7b8497}.chart-card{position:relative}.chart{width:100%;height:300px;margin-top:15px}.chart-empty{position:absolute;inset:150px 30px auto;text-align:center;color:#8a93a5}.chart-footer{display:flex;justify-content:space-between;color:#8a93a5;font-size:11px}.tabs{display:grid;grid-template-columns:1fr 1fr;padding:4px;background:#f0f2f6;border-radius:10px}.tabs button{border:0;background:transparent;padding:10px;border-radius:8px;font-weight:800}.tabs button.active{background:#d54545;color:#fff}.tabs button.active.sell{background:#2861d7}.estimate{display:flex;justify-content:space-between;margin:15px 0;padding:13px;background:#f6f7fa;border-radius:9px;font-size:12px}.quick{display:grid;grid-template-columns:repeat(4,1fr);gap:5px}.quick button{border:1px solid #dce2ee;background:#fff;border-radius:7px;padding:7px;font-size:11px}.pending{text-align:center;margin-top:10px;color:#b45d18;font-size:12px}.lower-grid{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin-top:14px}.flow-list>div{display:grid;grid-template-columns:1fr repeat(3,70px) 140px;align-items:center;padding:12px 0;border-bottom:1px solid #edf0f5;font-size:12px}.flow-list b{text-align:right}.buy{color:#d54545}.sell{color:#2861d7}.events a{display:block;padding:12px 0;border-bottom:1px solid #edf0f5;text-decoration:none;color:#172033}.events a span{display:block;font-size:9px;color:#3156d3;font-weight:900}.events a strong{font-size:13px}.ghost,.quick button,.tabs button{cursor:pointer}
@media(max-width:900px){.setup-shell{grid-template-columns:1fr;gap:30px}.setup-copy h1{font-size:42px}.content-grid,.lower-grid{grid-template-columns:1fr}.metric-grid{grid-template-columns:1fr 1fr}.market-pill{display:none}}@media(max-width:560px){.setup-shell,.dashboard{width:calc(100% - 20px);margin-top:24px}.setup-card{padding:20px}.setup-copy h1{font-size:36px}.principles{flex-wrap:wrap}.metric-grid{grid-template-columns:1fr 1fr}.market-head{align-items:start}.price strong{font-size:22px}.flow-list>div{grid-template-columns:1fr repeat(3,45px);gap:4px}.flow-list b{grid-column:1/-1;text-align:left}}
.flow-list strong small{display:block;color:#7751bd;font-size:9px}.assessment{margin-top:14px}.assessment .panel-head button{border:1px solid #dce2ee;background:#fff;border-radius:8px;padding:8px 11px;font-weight:700;cursor:pointer}.assessment-body{display:grid;grid-template-columns:180px 1fr 1.4fr;gap:20px;margin-top:18px}.score{padding:18px;background:#172033;color:#fff;border-radius:14px}.score strong{font-size:42px;line-height:1}.score span,.score b{display:block}.score span{font-size:10px;opacity:.6}.score b{margin-top:14px;font-size:14px}.findings p{margin:0 0 8px;padding:10px;background:#f5f7fb;border-radius:8px;font-size:12px}.lessons{display:grid;gap:8px}.lessons article{padding:10px 12px;border-left:3px solid #3156d3;background:#eef2ff}.lessons span{font-size:10px;font-weight:900;color:#3156d3}.lessons p{font-size:12px;margin:3px 0 0}@media(max-width:900px){.assessment-body{grid-template-columns:1fr}}
.impact-audit{margin:12px 0 0;padding:9px;background:#f5f7fb;border-radius:8px;color:#667086;font-size:10px;line-height:1.5}
.order-card textarea{width:100%;min-height:70px;resize:vertical;border:1px solid #dce2ee;border-radius:9px;padding:10px;font:inherit;font-size:12px}.order-card label small{color:#8a93a5}.order-card label b{float:right;color:#3156d3}.confidence{width:100%;accent-color:#3156d3}
.full-input{width:100%;border:1px solid #dce2ee;border-radius:10px;padding:12px;font:inherit}.setup-card label small{color:#8a93a5}.hint.connected{color:#147d64;font-weight:700}
.event-form{display:grid;grid-template-columns:1fr 100px;gap:7px;margin-top:14px;padding-top:14px;border-top:1px solid #edf0f5}.event-form input,.event-form select{border:1px solid #dce2ee;border-radius:8px;padding:9px;font:inherit;font-size:11px}.event-form button{grid-column:1/-1;border:0;border-radius:8px;padding:9px;background:#eef2ff;color:#3156d3;font-weight:800;cursor:pointer}
.classification-bar{display:flex;justify-content:space-between;align-items:center;margin-bottom:14px;padding:14px 18px}.classification-bar small{display:block;color:#7f899d;font-size:9px;font-weight:900}.classification-bar strong{display:inline-block;margin:4px 12px 0 0;font-size:11px}.unclassified{display:flex;align-items:center;gap:6px;font-size:11px}.unclassified select,.unclassified button{border:1px solid #dce2ee;background:#fff;border-radius:7px;padding:7px;font:inherit;font-size:10px}.unclassified button{background:#172033;color:#fff;cursor:pointer}
.llm-toggle{display:flex;align-items:flex-start;gap:10px;padding:12px;border:1px solid #d9e1fb;border-radius:10px;background:#f5f7ff}.llm-toggle input{margin-top:3px;accent-color:#3156d3}.llm-toggle span,.llm-toggle small{display:block}.llm-toggle strong{font-size:12px}.llm-toggle small{margin-top:3px;color:#737e94;font-weight:500}.social-round{margin-top:14px}.market-summary{margin:16px 0;padding:14px;background:#f5f7fb;border-radius:10px;line-height:1.65;font-size:13px}.social-grid{display:grid;grid-template-columns:repeat(2,1fr);gap:9px}.social-grid article{padding:13px;border:1px solid #e1e6f0;border-radius:11px}.social-grid header{display:flex;align-items:center;gap:7px}.social-grid header b{color:#3156d3;font-size:10px;text-transform:uppercase}.social-grid header span{font-size:10px;color:#727d91}.social-grid header em{margin-left:auto;font-size:10px;font-style:normal;font-weight:900}.social-grid p{margin:9px 0 6px;font-size:12px;line-height:1.55}.social-grid small{color:#8a93a5;font-size:10px}.risk-flags{display:flex;flex-wrap:wrap;gap:7px;margin-top:13px}.risk-flags b,.risk-flags span{padding:6px 8px;border-radius:7px;font-size:10px}.risk-flags b{background:#172033;color:#fff}.risk-flags span{background:#fff3e7;color:#91561e}@media(max-width:700px){.social-grid{grid-template-columns:1fr}}
.llm-orders{margin-top:20px;padding-top:18px;border-top:1px solid #e6eaf1}.llm-orders h3{margin:0 0 10px;font-size:14px}.llm-orders>div{display:grid;grid-template-columns:repeat(3,1fr);gap:7px;max-height:360px;overflow:auto}.llm-orders article{padding:10px;background:#f7f8fb;border-radius:9px}.llm-orders header{display:flex;align-items:center;gap:5px;font-size:9px}.llm-orders header span{color:#7e8798}.llm-orders header em{margin-left:auto;padding:3px 5px;border-radius:5px;font-style:normal;font-weight:900}.llm-orders header em.buy{color:#bb3030;background:#fff0f0}.llm-orders header em.sell{color:#2459c0;background:#edf3ff}.llm-orders header em.hold{color:#687183;background:#eceff4}.llm-orders p{margin:7px 0;font-size:10px;line-height:1.45}.llm-orders small{color:#80899a;font-size:9px}@media(max-width:900px){.llm-orders>div{grid-template-columns:1fr 1fr}}@media(max-width:560px){.llm-orders>div{grid-template-columns:1fr}}
</style>
