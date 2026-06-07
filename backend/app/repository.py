"""데이터 출처 추상화 — 이 프로젝트의 *유일한* 추상화.

이 파일의 역할: 분석 엔진이 "어디서 데이터가 오는지" 몰라도 되게 한다. 지금은 합성 데이터
(SyntheticRepository), 나중엔 사내 DB(DBRepository)로 교체하되 인터페이스(메서드 2개)는 동일.

  get_catalog()      -> 선택 화면용 메타(제품/L1/L3/필터값/현 SPEC)
  load_wafer_frame() -> 필터링된 wafer-level wide DataFrame
"""

from __future__ import annotations

from abc import ABC, abstractmethod

import pandas as pd

from . import synthgen


class DataRepository(ABC):
    """모든 데이터 출처가 따르는 계약."""

    @abstractmethod
    def get_catalog(self) -> dict:
        ...

    @abstractmethod
    def load_wafer_frame(self, request: dict) -> pd.DataFrame:
        ...


class SyntheticRepository(DataRepository):
    """정답이 주입된 합성 wafer 데이터를 메모리에 들고 제공한다."""

    def __init__(self) -> None:
        self._df = synthgen.generate()

    def get_catalog(self) -> dict:
        df = self._df
        current_specs = {
            feat: {"lower": lo, "upper": up, "target": tg}
            for feat, (lo, up, tg) in synthgen.CURRENT_SPECS.items()
        }
        return {
            "products": sorted(df["product_id"].unique().tolist()),
            "l1_features": synthgen.L1_FEATURES,
            "l3_items": synthgen.L3_ITEMS,
            "categorical_filters": {
                "process_step": sorted(df["process_step"].unique().tolist()),
                "equipment_id": sorted(df["equipment_id"].unique().tolist()),
                "path_id": sorted(df["path_id"].unique().tolist()),
                "customer_id": sorted(df["customer_id"].unique().tolist()),
            },
            "current_specs": current_specs,
        }

    def load_wafer_frame(self, request: dict) -> pd.DataFrame:
        df = self._df
        if request.get("product_id"):
            df = df[df["product_id"] == request["product_id"]]
        # 범주형 필터: {column: [values]}
        for col, values in (request.get("filters") or {}).items():
            if values:
                df = df[df[col].isin(values)]
        return df.reset_index(drop=True)


class DBRepository(DataRepository):
    """사내 DB 구현 (Pilot 이후). 동일 인터페이스, categorical 필터는 SQL WHERE로 push-down.

    지금은 계약만 정의한 스텁이다 — DATA_SOURCE=synthetic 인 한 호출되지 않는다.
    """

    def get_catalog(self) -> dict:
        raise NotImplementedError("DBRepository는 Pilot 데이터 준비 후 구현 (현재는 synthetic 사용)")

    def load_wafer_frame(self, request: dict) -> pd.DataFrame:
        raise NotImplementedError("DBRepository는 Pilot 데이터 준비 후 구현 (현재는 synthetic 사용)")


def get_repository(data_source: str) -> DataRepository:
    """config.DATA_SOURCE 문자열로 구현을 고른다 (FastAPI 의존성에서 사용)."""
    if data_source == "db":
        return DBRepository()
    return SyntheticRepository()
