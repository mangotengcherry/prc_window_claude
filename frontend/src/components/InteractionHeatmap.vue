<!-- 2D 교호작용 탐색: 두 L1 × L3의 cell별 불량률 heatmap. 탐색 전용(자동 SPEC 추천 없음). -->
<script setup lang="ts">
import { ref, onMounted, watch, onBeforeUnmount, computed } from 'vue'
import * as echarts from 'echarts'
import { storeToRefs } from 'pinia'
import { useAnalysisStore } from '../store'

const store = useAnalysisStore()
const { catalog, interactionResult } = storeToRefs(store)

const xFeat = ref('')
const yFeat = ref('')
const l3 = ref('')
const ready = computed(() => xFeat.value && yFeat.value && l3.value && xFeat.value !== yFeat.value)

watch(catalog, (c) => {
  if (!c) return
  xFeat.value = c.l1_features[0] ?? ''
  yFeat.value = c.l1_features[1] ?? c.l1_features[0] ?? ''
  l3.value = c.l3_items[0] ?? ''
}, { immediate: true })

const el = ref<HTMLDivElement>()
let chart: echarts.ECharts | null = null

function render() {
  const r = interactionResult.value
  if (!el.value || !r) return
  chart ??= echarts.init(el.value)
  const xCats = r.x_edges.slice(0, -1).map((e, i) => ((e + r.x_edges[i + 1]) / 2).toFixed(1))
  const yCats = r.y_edges.slice(0, -1).map((e, i) => ((e + r.y_edges[i + 1]) / 2).toFixed(1))
  const data = r.cells.map((c) => ({
    value: [c.x_index, c.y_index, c.defect_ppm],
    itemStyle: c.unreliable ? { borderColor: '#999', borderWidth: 1, borderType: 'dashed', opacity: 0.45 } : {},
  }))
  const ppmVals = r.cells.map((c) => c.defect_ppm)
  chart.setOption({
    title: { text: `${r.l1_feature_x} × ${r.l1_feature_y} → ${r.l3_item}`, left: 'center', textStyle: { fontSize: 14 } },
    tooltip: {
      position: 'top',
      formatter: (p: { data: { value: number[] } }) => {
        const cell = r.cells.find((c) => c.x_index === p.data.value[0] && c.y_index === p.data.value[1])
        return `${r.l1_feature_x}=${cell?.x_center}, ${r.l1_feature_y}=${cell?.y_center}<br/>`
          + `${cell?.defect_ppm} ppm · wafer ${cell?.wafer_count}${cell?.unreliable ? ' · ⚠표본부족' : ''}`
      },
    },
    grid: { left: 60, right: 20, top: 40, bottom: 60 },
    xAxis: { type: 'category', data: xCats, name: r.l1_feature_x },
    yAxis: { type: 'category', data: yCats, name: r.l1_feature_y },
    visualMap: {
      min: Math.min(...ppmVals), max: Math.max(...ppmVals),
      calculable: true, orient: 'horizontal', left: 'center', bottom: 10,
      inRange: { color: ['#2c7bb6', '#ffffbf', '#d7191c'] },
    },
    series: [{ type: 'heatmap', data, label: { show: false } }],
  }, true)
}

onMounted(render)
watch(interactionResult, render, { deep: true })
window.addEventListener('resize', () => chart?.resize())
onBeforeUnmount(() => { chart?.dispose(); chart = null })
</script>

<template>
  <div class="panel" v-if="catalog">
    <h3>5. 2D 교호작용 탐색</h3>
    <div class="controls">
      <label>X <select v-model="xFeat"><option v-for="f in catalog.l1_features" :key="f" :value="f">{{ f }}</option></select></label>
      <label>Y <select v-model="yFeat"><option v-for="f in catalog.l1_features" :key="f" :value="f">{{ f }}</option></select></label>
      <label>L3 <select v-model="l3"><option v-for="i in catalog.l3_items" :key="i" :value="i">{{ i }}</option></select></label>
      <button :disabled="!ready" @click="store.runInteraction(xFeat, yFeat, l3)">heatmap 보기</button>
    </div>
    <div ref="el" class="chart"></div>
  </div>
</template>

<style scoped>
.panel { border: 1px solid #ddd; border-radius: 8px; padding: 12px 16px; }
.controls { display: flex; gap: 14px; align-items: center; margin-bottom: 8px; }
.chart { height: 380px; width: 100%; }
button { padding: 6px 12px; cursor: pointer; }
</style>
