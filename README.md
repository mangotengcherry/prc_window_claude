# Process Window 분석 (Claude ver)

반도체 수율향상팀이 **L1 관리 인자(CD·THK 등)와 L3 불량(EDS) Item** 사이의 Process Window를
탐색해, 적정 **상/하한/Target SPEC**을 근거 데이터와 함께 결정하도록 돕는 웹 프로토타입.

엔지니어가 L1·L3를 고르면 → **우선순위 랭킹**으로 먼저 볼 조합을 정렬 → 선택한 조합의
**1D Window·SPEC 후보·생산성↔불량률 Trade-off**를 보여주고 → **2개 L1 교호작용**을 heatmap으로
탐색한다. 시스템은 SPEC을 자동 확정하지 않고 **의사결정 보조**만 한다.

> ⚠️ 데이터는 **정답(window)을 주입한 합성 데이터**로 동작한다(사내 DB 미연동). 불량률 수치는
> 구조(U자/L자/교호작용)가 보이도록 잡은 예시값이며 실제 ppm과 다르다. 프로토타입 검증용.

- 기술스택: **Vue 3 + TypeScript + ECharts** (프론트) / **FastAPI + pandas + CatBoost/SHAP** (백엔드)
- Python **3.10 호환** (`requires-python >=3.10`)

## 주요 기능

| 기능 | 설명 |
|---|---|
| 우선순위 랭킹 | L3별로 어떤 L1이 영향이 큰지 **CatBoost OOF SHAP**(영향도) + **isotonic R²**(window 설명력)로 정렬 |
| 1D Window 분석 | L1 구간별 불량률(ppm) + **wafer-bootstrap 신뢰구간**, 물량비, Lower/Upper/Target SPEC 후보 |
| Trade-off | **L1 값 구간**(x축) vs **생산손실(%)·월 순손익($)** 이중축 — SPEC 한계를 어디에 둘지 직관적으로 |
| 2D 교호작용 | 두 L1 × L3의 cell별 불량률 heatmap(탐색 전용), 표본 부족 cell은 unreliable 표시 |

## 화면 구성 (3-컬럼)

```
[좌] 제품·L1·L3 선택 / 필터 / 분석 실행
[중앙] 분석 결과 테이블(우선순위 랭킹) — 행 클릭 시 우측 구동
[우] Window 분석 + 후보 SPEC → 월 생산량·Chip 단가 입력 → Trade-off → 2D 교호작용
```

## 빠른 시작

```bash
# 1) 백엔드 (터미널 A) — http://localhost:8001 , API 문서 /docs
cd backend
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt   # 최초 1회
.venv/bin/uvicorn app.main:app --port 8001 --reload

# 2) 프론트 (터미널 B) — http://localhost:5175
cd frontend
npm install            # 최초 1회
npm run dev
```

## 코드 구조 — "한 기능 = 같은 이름 5파일"

기능 하나를 이해하려면 *같은 이름*의 5개 파일만 따라가면 된다.

| 기능 | 계약 | API | 로직 | 테스트 | 화면 |
|---|---|---|---|---|---|
| 카탈로그 | `schemas.py` / `types.ts` | `GET /api/catalog` | `repository.get_catalog` | `test_api` | `SelectionPanel.vue` |
| 랭킹 | `Rank*` | `POST /api/rank` | `analysis/ranking.py` | `test_ranking` | `PriorityList.vue` |
| 1D 윈도우 | `Single*` | `POST /api/analyze/single` | `analysis/window_1d.py` | `test_window_1d` | `WindowChart`·`TradeoffChart`·`SpecCandidateTable` |
| 2D 교호작용 | `Interaction*` | `POST /api/analyze/interaction` | `analysis/interaction_2d.py` | `test_interaction_2d` | `InteractionHeatmap.vue` |

```
backend/app/
  main.py        # ① 진입점 (FastAPI 생성·라우터 등록)
  config.py      # 설정(DATA_SOURCE=synthetic|db)
  api.py         # 모든 endpoint 한 파일 (handler는 얇게: 로드→analysis 호출→반환)
  schemas.py     # 요청/응답 모델 = 계약 = 문서(/docs 자동생성)
  repository.py  # 데이터 출처 추상화(유일한 추상화): Synthetic ↔ DB
  synthgen.py    # 정답 주입 합성 데이터
  analysis/      # 순수 함수(DataFrame in → dict out): _shared, ranking, window_1d, interaction_2d
frontend/src/
  App.vue        # ① 진입점 — 3-컬럼 레이아웃 조립
  api.ts store.ts types.ts   # 통신 / 상태(Pinia) / 타입(= schemas.py와 1:1)
  components/*.vue           # 화면 패널 1개 = 컴포넌트 1개
```

### Golden Path — 한 동작이 거치는 모든 파일
"cd_a × l3_x 선택 → 1D window 본다":
```
PriorityList.vue(행 클릭) → store.ts(runSingle) → api.ts(analyzeSingle)
  → POST /api/analyze/single → api.py → analysis/window_1d.py → analysis/_shared.py
  → schemas 직렬화 → WindowChart / TradeoffChart / SpecCandidateTable.vue 렌더
```
새 기능은 이 5파일 패턴을 그대로 복제한다.

## 테스트

```bash
cd backend && .venv/bin/python -m pytest        # 정답 복원 검증 (17 tests)
cd frontend && npm run typecheck && npm run build
```
핵심: 합성 데이터에 주입한 정답을 복원하는지 — U자(`cd_a→l3_x`) Target≈45, L자(`thk_b→l3_y`)
단측 상한, 랭킹은 정답 driver를 1위로.

## 핵심 분석 정의

- L3 = wafer-level `bad_chips/total_chips`(제품 내 wafer당 칩 수 동일).
- **분모 2개**: 생산손실 = gating **wafer** 비율 / 불량률(ppm) = **die** `Σbad/Σtotal×1e6`.
- **CI** = bin 내 wafer 재표집 bootstrap (die-level Wilson은 과소추정이라 미사용).
- **랭킹** = CatBoost OOF SHAP 영향도 우선 + isotonic R²(raw L1 아닌 **SHAP 기여**에 적용 → U자 보존).
- **경제성 구조**: 월 생산량(매) × Chip/Wafer × Chip 단가($) = 월 판매금액. (예: 10,000매 × 1,000 × $3 = $30,000,000)
- **월 순손익** = 불량 절감액(Δ불량 chip × **불량 손실 단가**) − 생산손실액(차단 chip × **Chip 단가**).
  두 단가를 분리해야 불량 절감 효과가 생산손실과 비교 가능해져 곡선이 window별로 달라지고 경제적 최적이 드러난다.
- **추천 SPEC은 기본값**일 뿐, 최종은 trade-off를 보고 엔지니어가 결정. 2D는 탐색 전용.

## 포트
백엔드 **8001** / 프론트 **5175**. (`DATA_SOURCE=db`로 두면 추후 `DBRepository`(사내 DB)로 교체)
