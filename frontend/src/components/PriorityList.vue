<!-- 우선순위 랭킹(분석 결과 테이블). L3별 영향도순. 행 클릭 → 그 L1×L3로 1D Window 분석.
     중앙 컬럼 안에 들어가므로 바깥 패널/제목은 두지 않는다(App.vue가 제목 제공). -->
<script setup lang="ts">
import { storeToRefs } from 'pinia'
import { useAnalysisStore } from '../store'

const store = useAnalysisStore()
const { rankResult, singleResult } = storeToRefs(store)

function isActive(l1: string, l3: string) {
  return singleResult.value?.l1_feature === l1 && singleResult.value?.l3_item === l3
}
</script>

<template>
  <div v-if="rankResult">
    <p class="sub">L3별 영향도순 · 행을 클릭하면 우측 Window 분석</p>
    <div v-for="(rows, l3) in rankResult.by_l3" :key="l3" class="l3block">
      <div class="l3title">{{ l3 }} <span class="muted">(baseline {{ rows[0]?.baseline_ppm }} ppm)</span></div>
      <table>
        <thead>
          <tr><th>#</th><th>L1</th><th>mean|SHAP|</th><th>iso R²</th><th>wafers</th></tr>
        </thead>
        <tbody>
          <tr
            v-for="r in rows" :key="r.l1_feature"
            :class="{ active: isActive(r.l1_feature, String(l3)) }"
            @click="store.runSingle(r.l1_feature, String(l3))"
          >
            <td>{{ r.rank }}</td>
            <td><b>{{ r.l1_feature }}</b><span v-if="r.caution_flags.length" class="flag" :title="r.caution_flags.join(', ')"> ⚠</span></td>
            <td>{{ r.mean_abs_shap.toFixed(5) }}</td>
            <td>{{ r.isotonic_r2.toFixed(3) }}</td>
            <td>{{ r.sample_wafer_count }}</td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</template>

<style scoped>
.sub { color: #888; font-size: 0.85em; margin: 0 0 10px; }
.l3block { margin-bottom: 14px; }
.l3title { font-weight: 700; margin-bottom: 4px; }
.muted { color: #999; font-weight: normal; font-size: 0.85em; }
table { width: 100%; border-collapse: collapse; font-size: 0.85em; }
th, td { text-align: left; padding: 5px 6px; border-bottom: 1px solid #eee; }
tbody tr { cursor: pointer; }
tbody tr:hover { background: #f5f7ff; }
tr.active { background: #e6efff; }
.flag { color: #b8860b; }
</style>
