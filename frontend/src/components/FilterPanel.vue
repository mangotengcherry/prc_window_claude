<!-- 범주형 필터(설비/path/출하처 등). 선택한 값만 분석 모집단에 포함된다(순도↑). -->
<script setup lang="ts">
import { storeToRefs } from 'pinia'
import { useAnalysisStore } from '../store'

const store = useAnalysisStore()
const { catalog, filters } = storeToRefs(store)

// 체크박스 토글: filters[col] 배열에 값 추가/제거
function toggle(col: string, value: string, checked: boolean) {
  const cur = filters.value[col] ?? []
  filters.value[col] = checked ? [...cur, value] : cur.filter((v) => v !== value)
}
function isChecked(col: string, value: string) {
  return (filters.value[col] ?? []).includes(value)
}
</script>

<template>
  <div class="panel" v-if="catalog">
    <h3>2. 필터 <small>(선택 안 하면 전체)</small></h3>
    <div v-for="(values, col) in catalog.categorical_filters" :key="col" class="row">
      <span>{{ col }}</span>
      <label v-for="v in values" :key="v" class="chk">
        <input
          type="checkbox"
          :checked="isChecked(col, v)"
          @change="toggle(col, v, ($event.target as HTMLInputElement).checked)"
        />
        {{ v }}
      </label>
    </div>
  </div>
</template>

<style scoped>
.panel { border: 1px solid #ddd; border-radius: 8px; padding: 12px 16px; }
.row { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; margin: 6px 0; }
.row > span:first-child { width: 110px; font-weight: 600; color: #555; }
.chk { font-weight: normal; }
small { color: #999; font-weight: normal; }
</style>
