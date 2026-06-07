// 모든 백엔드 호출 함수 한 곳. (vite proxy가 /api → localhost:8000 으로 넘겨준다)
import type { Catalog, RankResult, SingleResult, InteractionResult } from './types'

async function post<T>(url: string, body: unknown): Promise<T> {
  const res = await fetch(url, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
  if (!res.ok) throw new Error(`${url} 실패: ${res.status} ${await res.text()}`)
  return res.json() as Promise<T>
}

export function getCatalog(): Promise<Catalog> {
  return fetch('/api/catalog').then((r) => {
    if (!r.ok) throw new Error(`catalog 실패: ${r.status}`)
    return r.json()
  })
}

export function postRank(body: {
  product_id?: string | null
  l1_features: string[]
  l3_items: string[]
  filters?: Record<string, string[]>
}): Promise<RankResult> {
  return post('/api/rank', body)
}

export function analyzeSingle(body: {
  product_id?: string | null
  l1_feature: string
  l3_item: string
  filters?: Record<string, string[]>
}): Promise<SingleResult> {
  return post('/api/analyze/single', body)
}

export function analyzeInteraction(body: {
  product_id?: string | null
  l1_feature_x: string
  l1_feature_y: string
  l3_item: string
  filters?: Record<string, string[]>
}): Promise<InteractionResult> {
  return post('/api/analyze/interaction', body)
}
