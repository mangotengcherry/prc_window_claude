// 화면 상태 + 결과를 한 곳에 모은 Pinia store.
// 컴포넌트는 이 store의 state를 읽고 action을 호출하기만 한다.
import { defineStore } from 'pinia'
import { ref } from 'vue'
import * as api from './api'
import type { Catalog, RankResult, SingleResult, InteractionResult } from './types'

export const useAnalysisStore = defineStore('analysis', () => {
  // --- 선택 상태 ---
  const catalog = ref<Catalog | null>(null)
  const productId = ref<string | null>(null)
  const selectedL1 = ref<string[]>([])
  const selectedL3 = ref<string[]>([])
  const filters = ref<Record<string, string[]>>({})

  // --- 경제성 입력 (Trade-off의 월 순손익 계산용) ---
  // 구조: 월 생산량(매) × Chip/Wafer × Chip 단가 = 월 판매금액
  //   예) 10,000매 × 1,000 × $3 = $30,000,000
  const monthlyWafers = ref<number>(10_000) // 월 생산량 (wafer 매/월)
  const chipsPerWafer = ref<number>(1000) // wafer 1매당 chip 수
  const chipPrice = ref<number>(3) // Chip 단가 ($/chip) — 생산손실(매출) 환산
  const defectCost = ref<number>(50) // 불량 1개 손실 ($/불량) — 유출/스크랩 비용

  // --- 결과 ---
  const rankResult = ref<RankResult | null>(null)
  const singleResult = ref<SingleResult | null>(null)
  const interactionResult = ref<InteractionResult | null>(null)

  // --- UI 상태 ---
  const loading = ref(false)
  const error = ref<string | null>(null)

  async function run<T>(fn: () => Promise<T>, assign: (v: T) => void) {
    loading.value = true
    error.value = null
    try {
      assign(await fn())
    } catch (e) {
      error.value = e instanceof Error ? e.message : String(e)
    } finally {
      loading.value = false
    }
  }

  async function loadCatalog() {
    await run(api.getCatalog, (c) => {
      catalog.value = c
      productId.value = c.products[0] ?? null
      selectedL1.value = [...c.l1_features]
      selectedL3.value = [...c.l3_items]
    })
  }

  function runRank() {
    return run(
      () => api.postRank({
        product_id: productId.value,
        l1_features: selectedL1.value,
        l3_items: selectedL3.value,
        filters: filters.value,
      }),
      (r) => (rankResult.value = r),
    )
  }

  function runSingle(l1_feature: string, l3_item: string) {
    return run(
      () => api.analyzeSingle({ product_id: productId.value, l1_feature, l3_item, filters: filters.value }),
      (r) => (singleResult.value = r),
    )
  }

  function runInteraction(l1_feature_x: string, l1_feature_y: string, l3_item: string) {
    return run(
      () => api.analyzeInteraction({ product_id: productId.value, l1_feature_x, l1_feature_y, l3_item, filters: filters.value }),
      (r) => (interactionResult.value = r),
    )
  }

  return {
    catalog, productId, selectedL1, selectedL3, filters,
    monthlyWafers, chipsPerWafer, chipPrice, defectCost,
    rankResult, singleResult, interactionResult, loading, error,
    loadCatalog, runRank, runSingle, runInteraction,
  }
})
