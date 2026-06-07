<!-- 전체 레이아웃 (3-컬럼) — 여기서부터 읽으세요.
     [좌] 선택·필터·실행  |  [중앙] 분석 결과 테이블(랭킹)  |  [우] Window → Trade-off → 교호작용
     흐름: 좌측 선택→분석 실행 → 중앙 랭킹 → (행 클릭) 우측 Window/Trade-off / 교호작용은 독립 -->
<script setup lang="ts">
import { onMounted, computed } from 'vue'
import { storeToRefs } from 'pinia'
import { useAnalysisStore } from './store'
import SelectionPanel from './components/SelectionPanel.vue'
import FilterPanel from './components/FilterPanel.vue'
import PriorityList from './components/PriorityList.vue'
import WindowChart from './components/WindowChart.vue'
import EconomicInputs from './components/EconomicInputs.vue'
import TradeoffChart from './components/TradeoffChart.vue'
import SpecCandidateTable from './components/SpecCandidateTable.vue'
import InteractionHeatmap from './components/InteractionHeatmap.vue'

const store = useAnalysisStore()
const { loading, error, singleResult, rankResult, catalog, selectedL1, selectedL3 } = storeToRefs(store)

const canRun = computed(() => !loading.value && selectedL1.value.length > 0 && selectedL3.value.length > 0)

onMounted(() => store.loadCatalog())
</script>

<template>
  <div class="app">
    <header>
      <h1>Process Window 분석 <small>(Claude ver · 프로토타입)</small></h1>
      <span v-if="loading" class="status">분석 중…</span>
      <span v-if="error" class="status err">⚠ {{ error }}</span>
    </header>

    <p v-if="!catalog && !error" class="hint">백엔드(localhost:8001) 연결 중… 서버를 먼저 실행하세요.</p>

    <div class="grid">
      <!-- 좌측: 입력 컨트롤 -->
      <aside class="col-controls">
        <SelectionPanel />
        <FilterPanel />
        <button class="run" :disabled="!canRun" @click="store.runRank()">분석 실행</button>
      </aside>

      <!-- 중앙: 분석 결과 테이블(우선순위 랭킹) -->
      <section class="col-table">
        <h3>분석 결과 테이블</h3>
        <PriorityList v-if="rankResult" />
        <p v-else class="hint">좌측에서 선택 후 <b>분석 실행</b>을 누르면 우선순위가 표시됩니다.</p>
      </section>

      <!-- 우측: 분석 시각화 -->
      <section class="col-analysis">
        <div class="panel">
          <h3>Window 분석 (L1 vs L3)</h3>
          <template v-if="singleResult">
            <WindowChart />
            <SpecCandidateTable />
          </template>
          <p v-else class="hint">← 중앙 표에서 행을 클릭하면 해당 L1×L3 Window가 표시됩니다.</p>
        </div>

        <EconomicInputs />

        <div class="panel">
          <h3>L1 구간별 Trade-off <small>(L1 값 vs 생산손실 · 월 순손익)</small></h3>
          <TradeoffChart v-if="singleResult" />
          <p v-else class="hint">중앙 표에서 행을 클릭하세요.</p>
        </div>

        <InteractionHeatmap />
      </section>
    </div>
  </div>
</template>

<style scoped>
.app { max-width: 1500px; margin: 0 auto; padding: 16px 24px; font-family: -apple-system, system-ui, sans-serif; color: #222; }
header { display: flex; align-items: baseline; gap: 14px; border-bottom: 2px solid #3b6fd4; padding-bottom: 8px; }
h1 { font-size: 1.3rem; } h1 small { color: #888; font-size: 0.7em; }
.status { font-size: 0.9em; color: #3b6fd4; } .status.err { color: #c0392b; }
.hint { color: #888; padding: 12px; }

/* 3-컬럼: 컨트롤 / 결과 테이블 / 분석 */
.grid { display: grid; grid-template-columns: 240px 380px 1fr; gap: 16px; margin-top: 14px; align-items: start; }
.col-controls > *, .col-analysis > * { margin-bottom: 16px; }
.col-controls .run { width: 100%; padding: 10px; font-weight: 600; cursor: pointer; border: 1px solid #3b6fd4; background: #3b6fd4; color: #fff; border-radius: 6px; }
.col-controls .run:disabled { background: #aac; border-color: #aac; cursor: not-allowed; }
.col-table { border: 1px solid #ddd; border-radius: 8px; padding: 12px 14px; position: sticky; top: 8px; max-height: calc(100vh - 40px); overflow: auto; }
.col-table > h3 { margin-top: 0; }
.panel { border: 1px solid #ddd; border-radius: 8px; padding: 12px 16px; }
.panel h3 small { color: #999; font-weight: normal; font-size: 0.8em; }

@media (max-width: 1100px) { .grid { grid-template-columns: 1fr; } .col-table { position: static; max-height: none; } }
</style>
