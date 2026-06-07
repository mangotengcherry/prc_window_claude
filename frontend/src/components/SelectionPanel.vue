<!-- 제품/L1/L3 선택. (분석 실행 버튼은 좌측 컬럼 맨 아래 App.vue에 있음) -->
<script setup lang="ts">
import { storeToRefs } from 'pinia'
import { useAnalysisStore } from '../store'

const store = useAnalysisStore()
const { catalog, productId, selectedL1, selectedL3 } = storeToRefs(store)
</script>

<template>
  <div class="panel" v-if="catalog">
    <label class="row">
      <span>제품 선택</span>
      <select v-model="productId">
        <option v-for="p in catalog.products" :key="p" :value="p">{{ p }}</option>
      </select>
    </label>

    <div class="row">
      <span>L1 선택</span>
      <div class="opts">
        <label v-for="f in catalog.l1_features" :key="f" class="chk">
          <input type="checkbox" :value="f" v-model="selectedL1" /> {{ f }}
        </label>
      </div>
    </div>

    <div class="row">
      <span>L3 선택</span>
      <div class="opts">
        <label v-for="i in catalog.l3_items" :key="i" class="chk">
          <input type="checkbox" :value="i" v-model="selectedL3" /> {{ i }}
        </label>
      </div>
    </div>
  </div>
</template>

<style scoped>
.panel { border: 1px solid #ddd; border-radius: 8px; padding: 12px 14px; }
.row { display: flex; flex-direction: column; gap: 6px; margin: 10px 0; }
.row > span:first-child { font-weight: 600; color: #555; }
.opts { display: flex; flex-wrap: wrap; gap: 8px 12px; }
.chk { font-weight: normal; }
select { padding: 4px 6px; }
</style>
