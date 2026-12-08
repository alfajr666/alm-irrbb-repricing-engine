"""Pydantic v2 models validating the processed inputs in data/processed/."""

from __future__ import annotations

from pydantic import BaseModel, Field, field_validator, model_validator


class CurveNode(BaseModel):
    ccy: str
    tenor_years: float = Field(gt=0)
    par_yield_dec: float = Field(gt=-0.01, lt=0.5)
    as_of: str
    source_ref: str


class BalanceLine(BaseModel):
    key: str
    ccy: str
    side: str
    amount_idr_bn: float = Field(gt=0)
    source_items: str

    @field_validator("ccy")
    @classmethod
    def _ccy(cls, v):
        if v not in ("IDR", "USD"):
            raise ValueError("ccy must be IDR or USD")
        return v

    @field_validator("side")
    @classmethod
    def _side(cls, v):
        if v not in ("A", "L"):
            raise ValueError("side must be A or L")
        return v


class Band(BaseModel):
    lo_years: float = Field(ge=0)
    hi_years: float = Field(gt=0)
    weight: float = Field(gt=0)

    @model_validator(mode="after")
    def _order(self):
        if self.hi_years <= self.lo_years:
            raise ValueError("hi_years must exceed lo_years")
        return self


class Calibration(BaseModel):
    fixed_asset_band_shares: dict[str, float]
    floating_asset_band_shares: dict[str, float]
    fixed_share_of_interest_bearing_assets: float = Field(gt=0, lt=1)
    fixed_loan_share: float = Field(gt=0, lt=1)
    loan_bullet_share: float = Field(gt=0, lt=1)
    floating_reset_3m_weight: float = Field(gt=0, lt=1)
    loan_maturity_bands: list[Band]
    td_maturity_bands: list[Band]

    @field_validator("loan_maturity_bands", "td_maturity_bands")
    @classmethod
    def _weights_sum(cls, v):
        total = sum(b.weight for b in v)
        if abs(total - 1.0) > 1e-9:
            raise ValueError(f"band weights must sum to 1, got {total}")
        return v


class Macro(BaseModel):
    as_of: str
    jisdor_idr_per_usd: float = Field(gt=1000)
    bi_rate_dec: float = Field(gt=0, lt=0.3)
    tier1_idr_bn: float = Field(gt=0)
    tier1_idr_bn_2026_06_30: float = Field(gt=0)
    usd_liquid_pool_idr_bn: float = Field(gt=0)
    idr_liquid_pool_idr_bn: float = Field(gt=0)


class DisclosedIRRBB(BaseModel):
    entity: str
    currency_block: str
    measure: str
    scenario: str
    value_loss_positive_idr_bn: float
