// 백엔드 schemas.py 와 1:1 대응하는 TypeScript 타입.
// 한쪽을 바꾸면 다른 쪽도 같이 바꾼다(같은 데이터 모양을 양쪽에서 본다).

export interface Catalog {
  products: string[]
  l1_features: string[]
  l3_items: string[]
  categorical_filters: Record<string, string[]>
  current_specs: Record<string, { lower: number | null; upper: number | null; target: number | null }>
}

// ---- ranking (/api/rank) ----
export interface RankRow {
  l1_feature: string
  l3_item: string
  rank: number
  mean_abs_shap: number
  normalized_mean_abs_shap: number
  isotonic_r2: number
  sample_wafer_count: number
  total_dies_sum: number
  baseline_ppm: number
  is_numeric_spec_candidate: boolean
  caution_flags: string[]
}
export interface RankResult {
  by_l3: Record<string, RankRow[]>
  global: RankRow[]
}

// ---- 1D window (/api/analyze/single) ----
export interface Bin {
  bin_index: number
  l1_low: number
  l1_high: number
  l1_center: number
  wafer_count: number
  defect_ppm: number
  ci_low_ppm: number
  ci_high_ppm: number
  volume_share: number
}
export interface TradeoffPoint {
  threshold_type: 'lower' | 'upper'
  threshold: number
  pass_wafer_count: number
  production_loss: number
  residual_ppm: number
  ppm_improvement: number
}
export interface SpecCandidate {
  lower: number | null
  upper: number | null
  target: number | null
  pass_wafer_count: number
  production_loss: number
  residual_ppm: number
  ppm_improvement: number
}
export interface SingleResult {
  l1_feature: string
  l3_item: string
  population_wafers: number
  baseline_ppm: number
  bins: Bin[]
  tradeoff: TradeoffPoint[]
  recommended: SpecCandidate | null
  current_spec: (SpecCandidate & { lower: number | null; upper: number | null; target: number | null }) | null
}

// ---- 2D interaction (/api/analyze/interaction) ----
export interface Cell {
  x_index: number
  y_index: number
  x_center: number
  y_center: number
  wafer_count: number
  defect_ppm: number
  volume_share: number
  unreliable: boolean
}
export interface InteractionResult {
  l1_feature_x: string
  l1_feature_y: string
  l3_item: string
  x_edges: number[]
  y_edges: number[]
  population_wafers: number
  cells: Cell[]
}
