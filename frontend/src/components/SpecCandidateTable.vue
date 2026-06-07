<!-- 추천 SPEC 후보 vs 현재 SPEC 비교 표. -->
<script setup lang="ts">
import { computed } from 'vue'
import { storeToRefs } from 'pinia'
import { useAnalysisStore } from '../store'

const store = useAnalysisStore()
const { singleResult } = storeToRefs(store)

const rows = computed(() => {
  const r = singleResult.value
  if (!r) return []
  const list: { label: string; spec: typeof r.recommended }[] = []
  if (r.current_spec) list.push({ label: '현재 SPEC', spec: r.current_spec })
  if (r.recommended) list.push({ label: '추천 SPEC', spec: r.recommended })
  return list
})
const fmt = (v: number | null) => (v === null || v === undefined ? '—' : v)
</script>

<template>
  <div v-if="singleResult">
    <h4>후보 SPEC <small>(추천은 기본값 — 최종 결정은 trade-off를 보고 엔지니어가)</small></h4>
    <table>
      <thead>
        <tr><th></th><th>Lower</th><th>Upper</th><th>Target</th><th>생산손실(wafer)</th><th>잔여 ppm</th><th>개선 ppm</th></tr>
      </thead>
      <tbody>
        <tr v-for="row in rows" :key="row.label" :class="{ rec: row.label === '추천 SPEC' }">
          <td><b>{{ row.label }}</b></td>
          <td>{{ fmt(row.spec!.lower) }}</td>
          <td>{{ fmt(row.spec!.upper) }}</td>
          <td>{{ fmt(row.spec!.target) }}</td>
          <td>{{ (row.spec!.production_loss * 100).toFixed(1) }}%</td>
          <td>{{ row.spec!.residual_ppm }}</td>
          <td class="imp">▼ {{ row.spec!.ppm_improvement }}</td>
        </tr>
      </tbody>
    </table>
    <p class="muted">baseline 불량률: {{ singleResult.baseline_ppm }} ppm · 분석 wafer {{ singleResult.population_wafers }}장</p>
  </div>
</template>

<style scoped>
h4 { margin-bottom: 6px; }
small { color: #999; font-weight: normal; }
table { width: 100%; border-collapse: collapse; font-size: 0.9em; }
th, td { text-align: right; padding: 5px 8px; border-bottom: 1px solid #eee; }
th:first-child, td:first-child { text-align: left; }
tr.rec { background: #eafaf0; }
.imp { color: #1a8a4a; }
.muted { color: #888; font-size: 0.85em; }
</style>
