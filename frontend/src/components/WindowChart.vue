<!-- 1D Window: L1 구간별 불량률(ppm)+신뢰구간 + 물량비. 추천/현재 SPEC을 세로선으로 표시. -->
<script setup lang="ts">
import { ref, onMounted, watch, onBeforeUnmount } from 'vue'
import * as echarts from 'echarts'
import { storeToRefs } from 'pinia'
import { useAnalysisStore } from '../store'

const { singleResult } = storeToRefs(useAnalysisStore())
const el = ref<HTMLDivElement>()
let chart: echarts.ECharts | null = null

function specLines() {
  const r = singleResult.value
  const lines: Record<string, unknown>[] = []
  const add = (v: number | null | undefined, color: string, name: string) => {
    if (v !== null && v !== undefined) lines.push({ xAxis: v, lineStyle: { color, type: 'dashed' }, label: { formatter: name } })
  }
  if (r?.recommended) {
    add(r.recommended.lower, '#d33', '추천L'); add(r.recommended.upper, '#d33', '추천U')
    add(r.recommended.target, '#1a8a4a', 'Target')
  }
  if (r?.current_spec) { add(r.current_spec.lower, '#999', '현L'); add(r.current_spec.upper, '#999', '현U') }
  return lines
}

function render() {
  const r = singleResult.value
  if (!el.value || !r) return
  chart ??= echarts.init(el.value)
  const ppm = r.bins.map((b) => [b.l1_center, b.defect_ppm])
  const ciLow = r.bins.map((b) => [b.l1_center, b.ci_low_ppm])
  const ciHigh = r.bins.map((b) => [b.l1_center, b.ci_high_ppm])
  const vol = r.bins.map((b) => [b.l1_center, +(b.volume_share * 100).toFixed(2)])
  chart.setOption({
    title: { text: `${r.l1_feature} → ${r.l3_item} (1D Window)`, left: 'center', textStyle: { fontSize: 14 } },
    tooltip: { trigger: 'axis' },
    legend: { bottom: 0, data: ['불량률(ppm)', 'CI 하한', 'CI 상한', '물량비(%)'] },
    grid: { left: 60, right: 60, top: 40, bottom: 40 },
    xAxis: { type: 'value', name: r.l1_feature, scale: true },
    yAxis: [
      { type: 'value', name: 'ppm', position: 'left' },
      { type: 'value', name: '물량%', position: 'right', max: 100 },
    ],
    series: [
      { name: 'CI 하한', type: 'line', data: ciLow, lineStyle: { type: 'dashed', width: 1, color: '#bbb' }, symbol: 'none' },
      { name: 'CI 상한', type: 'line', data: ciHigh, lineStyle: { type: 'dashed', width: 1, color: '#bbb' }, symbol: 'none' },
      {
        name: '불량률(ppm)', type: 'line', data: ppm, smooth: true,
        lineStyle: { width: 2, color: '#3b6fd4' }, itemStyle: { color: '#3b6fd4' },
        markLine: { symbol: 'none', data: specLines() },
      },
      { name: '물량비(%)', type: 'bar', yAxisIndex: 1, data: vol, itemStyle: { color: 'rgba(150,150,150,0.25)' }, barWidth: '40%' },
    ],
  }, true)
}

onMounted(render)
watch(singleResult, render, { deep: true })
window.addEventListener('resize', () => chart?.resize())
onBeforeUnmount(() => { chart?.dispose(); chart = null })
</script>

<template>
  <div ref="el" class="chart"></div>
</template>

<style scoped>
.chart { height: 340px; width: 100%; }
</style>
