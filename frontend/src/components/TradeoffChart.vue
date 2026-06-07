<!-- L1 구간별 Trade-off: x축 = L1 값(SPEC 한계 후보), 이중 y축.
       좌축 = 생산손실(%) , 우축 = 월 순손익($)
     상한/하한 sweep을 함께 그려 window 전체를 보여준다. 추천 SPEC은 수직선.
       월 chip 수 = 월 생산량(매) × Chip/Wafer
       월 순손익 = 불량 절감액(Δ불량 chip × 불량 손실 단가) − 생산손실액(차단 chip × Chip 단가) -->
<script setup lang="ts">
import { ref, onMounted, watch, onBeforeUnmount } from 'vue'
import * as echarts from 'echarts'
import { storeToRefs } from 'pinia'
import { useAnalysisStore } from '../store'

const { singleResult, monthlyWafers, chipsPerWafer, chipPrice, defectCost } = storeToRefs(useAnalysisStore())
const el = ref<HTMLDivElement>()
let chart: echarts.ECharts | null = null

const won = (v: number) => `$${Math.round(v).toLocaleString()}`

// 한 후보(생산손실 L=wafer 비율, 잔여 ppm r)의 월 순손익
function net(loss: number, residualPpm: number): number {
  const Nchips = (monthlyWafers.value || 0) * (chipsPerWafer.value || 0)
  const P = chipPrice.value || 0
  const D = defectCost.value || 0
  const b = singleResult.value?.baseline_ppm ?? 0
  const pass = 1 - loss
  const saving = (Nchips * (b - pass * residualPpm)) / 1e6 * D
  const lossCost = Nchips * loss * P
  return Math.round(saving - lossCost)
}

// kind sweep을 L1 값(threshold) 오름차순으로
function sweep(kind: 'lower' | 'upper') {
  const r = singleResult.value
  if (!r) return [] as { x: number; loss: number; net: number }[]
  return r.tradeoff
    .filter((t) => t.threshold_type === kind)
    .map((t) => ({ x: t.threshold, loss: +(t.production_loss * 100).toFixed(2), net: net(t.production_loss, t.residual_ppm) }))
    .sort((a, b) => a.x - b.x)
}

function render() {
  const r = singleResult.value
  if (!el.value || !r) return
  chart ??= echarts.init(el.value)
  const up = sweep('upper')
  const lo = sweep('lower')

  // 추천 SPEC 수직선
  const specLines: Record<string, unknown>[] = []
  if (r.recommended?.lower != null) specLines.push({ xAxis: r.recommended.lower, label: { formatter: '추천 하한' }, lineStyle: { color: '#1a8a4a', type: 'dashed' } })
  if (r.recommended?.upper != null) specLines.push({ xAxis: r.recommended.upper, label: { formatter: '추천 상한' }, lineStyle: { color: '#1a8a4a', type: 'dashed' } })

  const BLUE = '#3b6fd4', ORANGE = '#e08a3c'
  chart.setOption({
    title: { text: `${r.l1_feature} 구간별 생산손실 · 월 순손익`, left: 'center', textStyle: { fontSize: 14 } },
    tooltip: {
      trigger: 'axis',
      formatter: (ps: { axisValue: number; marker: string; seriesName: string; value: number[] }[]) => {
        let s = `${r.l1_feature} = <b>${ps[0]?.axisValue}</b><br/>`
        for (const p of ps) {
          const v = p.seriesName.includes('순손익') ? won(p.value[1]) : `${p.value[1]}%`
          s += `${p.marker} ${p.seriesName}: ${v}<br/>`
        }
        return s
      },
    },
    legend: { bottom: 0, data: ['생산손실%(상한)', '생산손실%(하한)', '월 순손익(상한)', '월 순손익(하한)'] },
    grid: { left: 60, right: 90, top: 40, bottom: 50 },
    xAxis: { type: 'value', name: `${r.l1_feature} 값`, scale: true },
    yAxis: [
      { type: 'value', name: '생산손실 %', position: 'left', min: 0, max: 100 },
      { type: 'value', name: '월 순손익 $', position: 'right', axisLabel: { formatter: (v: number) => v.toLocaleString() } },
    ],
    series: [
      {
        name: '생산손실%(상한)', type: 'line', yAxisIndex: 0, smooth: true, symbol: 'none',
        data: up.map((p) => [p.x, p.loss]), lineStyle: { color: BLUE, width: 2 }, itemStyle: { color: BLUE },
        markLine: { symbol: 'none', data: specLines },
      },
      {
        name: '생산손실%(하한)', type: 'line', yAxisIndex: 0, smooth: true, symbol: 'none',
        data: lo.map((p) => [p.x, p.loss]), lineStyle: { color: ORANGE, width: 2 }, itemStyle: { color: ORANGE },
      },
      {
        name: '월 순손익(상한)', type: 'line', yAxisIndex: 1, smooth: true, symbol: 'none',
        data: up.map((p) => [p.x, p.net]), lineStyle: { color: BLUE, width: 2, type: 'dashed' }, itemStyle: { color: BLUE },
        markLine: { silent: true, symbol: 'none', data: [{ yAxis: 0, lineStyle: { color: '#bbb' } }] },
      },
      {
        name: '월 순손익(하한)', type: 'line', yAxisIndex: 1, smooth: true, symbol: 'none',
        data: lo.map((p) => [p.x, p.net]), lineStyle: { color: ORANGE, width: 2, type: 'dashed' }, itemStyle: { color: ORANGE },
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
.chart { height: 360px; width: 100%; }
</style>
