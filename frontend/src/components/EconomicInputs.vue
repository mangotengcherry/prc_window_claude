<!-- 월 생산량 / Chip 단가 입력. Trade-off의 '월 순손익' 축 계산에 쓰인다. -->
<script setup lang="ts">
import { storeToRefs } from 'pinia'
import { useAnalysisStore } from '../store'

const { monthlyVolume, chipPrice, defectCost } = storeToRefs(useAnalysisStore())
</script>

<template>
  <div class="econ">
    <label class="box">
      <span>월 생산량 입력</span>
      <input type="number" min="0" step="10000" v-model.number="monthlyVolume" />
      <small>chip/월</small>
    </label>
    <label class="box">
      <span>Chip 단가 입력</span>
      <input type="number" min="0" step="100" v-model.number="chipPrice" />
      <small>₩/chip</small>
    </label>
    <label class="box">
      <span>불량 손실 단가</span>
      <input type="number" min="0" step="1000" v-model.number="defectCost" />
      <small>₩/불량</small>
    </label>
  </div>
</template>

<style scoped>
.econ { display: flex; gap: 12px; }
.box { display: flex; align-items: center; gap: 8px; border: 1px solid #ccd; border-radius: 6px; padding: 8px 12px; }
.box > span { font-weight: 600; color: #555; white-space: nowrap; }
.box input { width: 120px; padding: 4px 6px; }
.box small { color: #999; }
</style>
