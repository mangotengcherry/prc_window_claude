<!-- L1 구간별 Trade-off: 생산비율(%) vs 월 순손익($).
     월 순손익 = 불량 절감액 − 생산손실액  (월 chip 수 = 월 생산량(매) × Chip/Wafer)
       · 불량 절감액 = (baseline 불량 − 후보 불량) chip × 단가
       · 생산손실액  = 차단된(gating) chip × 단가
     순손익이 최대인 지점이 경제적 최적 SPEC이다. -->
<script setup lang="ts">
import { ref, onMounted, watch, onBeforeUnmount } from 'vue'
import * as echarts from 'echarts'
import { storeToRefs } from 'pinia'
import { useAnalysisStore } from '../store'

const { singleResult, monthlyWafers, chipsPerWafer, chipPrice, defectCost } = storeToRefs(useAnalysisStore())
const el = ref<HTMLDivElement>()
let chart: echarts.ECharts | null = null

// 한 후보(생산손실 L=wafer 비율, 잔여 ppm r)에 대한 월 순손익과 분해값
//   월 chip 수 = 월 생산량(매) × Chip/Wafer
//   불량 절감액 = (baseline 불량 − 후보 불량) chip × 불량 손실 단가
//   생산손실액  = 차단(gating) chip × Chip 단가  (= 차단 wafer × wafer 판가)
function economics(loss: number, residualPpm: number) {
  const Nchips = (monthlyWafers.value || 0) * (chipsPerWafer.value || 0)
  const P = chipPrice.value || 0
  const D = defectCost.value || 0
  const b = singleResult.value?.baseline_ppm ?? 0
  const pass = 1 - loss
  const saving = (Nchips * (b - pass * residualPpm)) / 1e6 * D // 불량 절감액
  const lossCost = Nchips * loss * P // 생산손실액
  return { passPct: +(pass * 100).toFixed(2), net: Math.round(saving - lossCost), saving: Math.round(saving), lossCost: Math.round(lossCost) }
}

function points(kind: 'lower' | 'upper') {
  const r = singleResult.value
  if (!r) return []
  return r.tradeoff
    .filter((t) => t.threshold_type === kind)
    .map((t) => {
      const e = economics(t.production_loss, t.residual_ppm)
      return { value: [e.passPct, e.net], saving: e.saving, lossCost: e.lossCost, threshold: t.threshold }
    })
}

const won = (v: number) => `$${v.toLocaleString()}`

function render() {
  const r = singleResult.value
  if (!el.value || !r) return
  chart ??= echarts.init(el.value)
  const lower = points('lower')
  const upper = points('upper')
  const all = [...lower, ...upper]
  // 경제적 최적(순손익 최대) 지점
  const best = all.reduce((a, b) => (b.value[1] > a.value[1] ? b : a), all[0])
  const rec = r.recommended
    ? [(() => { const e = economics(r.recommended.production_loss, r.recommended.residual_ppm); return { value: [e.passPct, e.net] } })()]
    : []

  chart.setOption({
    title: { text: '생산비율 ↔ 월 순손익 Trade-off', left: 'center', textStyle: { fontSize: 14 } },
    tooltip: {
      trigger: 'item',
      formatter: (p: { data: { value: number[]; saving?: number; lossCost?: number } }) => {
        const d = p.data
        let s = `생산비율 ${d.value[0]}%<br/>월 순손익 <b>${won(d.value[1])}</b>`
        if (d.saving !== undefined) s += `<br/>· 불량절감 ${won(d.saving)}<br/>· 생산손실 -${won(d.lossCost ?? 0)}`
        return s
      },
    },
    legend: { bottom: 0, data: ['하한 후보', '상한 후보', '추천', '경제적 최적'] },
    grid: { left: 80, right: 30, top: 40, bottom: 40 },
    xAxis: { type: 'value', name: '생산비율 %', max: 100 },
    yAxis: { type: 'value', name: '월 순손익($)', axisLabel: { formatter: (v: number) => v.toLocaleString() } },
    series: [
      { name: '하한 후보', type: 'scatter', data: lower, symbolSize: 8, itemStyle: { color: '#e08a3c' } },
      { name: '상한 후보', type: 'scatter', data: upper, symbolSize: 8, itemStyle: { color: '#3b6fd4' } },
      { name: '추천', type: 'scatter', data: rec, symbolSize: 18, symbol: 'diamond', itemStyle: { color: '#1a8a4a' } },
      {
        name: '경제적 최적', type: 'scatter', data: best ? [best] : [], symbolSize: 16, symbol: 'pin',
        itemStyle: { color: '#c0392b' }, markLine: { silent: true, symbol: 'none', data: [{ yAxis: 0, lineStyle: { color: '#aaa', type: 'dashed' } }] },
      },
    ],
  }, true)
}

onMounted(render)
watch([singleResult, monthlyWafers, chipsPerWafer, chipPrice, defectCost], render, { deep: true })
window.addEventListener('resize', () => chart?.resize())
onBeforeUnmount(() => { chart?.dispose(); chart = null })
</script>

<template>
  <div ref="el" class="chart"></div>
</template>

<style scoped>
.chart { height: 340px; width: 100%; }
</style>
