<!-- 경제성 입력. 구조: 월 생산량(매) × Chip/Wafer × Chip 단가 = 월 판매금액.
     Trade-off의 '월 순손익' 축 계산에 쓰인다. -->
<script setup lang="ts">
import { computed } from 'vue'
import { storeToRefs } from 'pinia'
import { useAnalysisStore } from '../store'

const { monthlyWafers, chipsPerWafer, chipPrice, defectCost } = storeToRefs(useAnalysisStore())

const usd = (v: number) => `$${Math.round(v).toLocaleString()}`
const waferPrice = computed(() => (chipsPerWafer.value || 0) * (chipPrice.value || 0))
const monthlySales = computed(() => (monthlyWafers.value || 0) * waferPrice.value)
</script>

<template>
  <div class="econ-wrap">
    <div class="econ">
      <label class="box">
        <span>월 생산량</span>
        <input type="number" min="0" step="1000" v-model.number="monthlyWafers" />
        <small>매/월</small>
      </label>
      <label class="box">
        <span>Chip / Wafer</span>
        <input type="number" min="1" step="100" v-model.number="chipsPerWafer" />
        <small>chip/매</small>
      </label>
      <label class="box">
        <span>Chip 단가</span>
        <input type="number" min="0" step="0.5" v-model.number="chipPrice" />
        <small>$/chip</small>
      </label>
      <label class="box">
        <span>불량 손실 단가</span>
        <input type="number" min="0" step="1" v-model.number="defectCost" />
        <small>$/불량</small>
      </label>
    </div>
    <p class="derived">
      Wafer 판가 <b>{{ usd(waferPrice) }}</b> · 월 판매금액 <b>{{ usd(monthlySales) }}</b>
    </p>
  </div>
</template>

<style scoped>
.econ-wrap { display: flex; flex-direction: column; gap: 6px; }
.econ { display: flex; gap: 12px; flex-wrap: wrap; }
.box { display: flex; align-items: center; gap: 8px; border: 1px solid #ccd; border-radius: 6px; padding: 8px 12px; }
.box > span { font-weight: 600; color: #555; white-space: nowrap; }
.box input { width: 96px; padding: 4px 6px; }
.box small { color: #999; }
.derived { margin: 0; color: #666; font-size: 0.9em; }
.derived b { color: #1a8a4a; }
</style>
