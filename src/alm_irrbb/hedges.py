"""Mitigants: pay-fixed interest rate swap and fixed-to-floating loan conversion."""

from __future__ import annotations

import numpy as np
import pandas as pd

from .curve import Curve
from .portfolio import COLUMNS

SWAP_FLOAT_RESET_YEARS = 0.25


def irs_pay_fixed(ccy: str, notional: float, tenor_years: float, id_start: int = 10**7):
    """Pay-fixed / receive-floating swap as two legs inside the book.

    Receive-floating leg: an asset whose notional is slotted at the next reset (mid-period).
    Pay-fixed leg: a bullet fixed liability of the same notional and tenor; its coupon is the par
    rate from the curve, so the swap has zero value at inception.
    """
    if notional < 0 or tenor_years <= 0:
        raise ValueError("notional must be >= 0 and tenor > 0")
    rows = [
        (
            id_start,
            ccy,
            "irs_receive_floating",
            "A",
            "floating",
            notional,
            tenor_years,
            SWAP_FLOAT_RESET_YEARS,
            SWAP_FLOAT_RESET_YEARS / 2.0,
            "bullet",
            None,
        ),
        (
            id_start + 1,
            ccy,
            "irs_pay_fixed",
            "L",
            "fixed",
            notional,
            tenor_years,
            np.nan,
            np.nan,
            "bullet",
            None,
        ),
    ]
    return pd.DataFrame(rows, columns=COLUMNS)


def irs_carry_cost(curve: Curve, notional: float, tenor_years: float) -> float:
    """Annual base-case carry cost of a pay-fixed swap: (par swap rate - floating reference) * N.

    The floating reference is the zero rate at the reset horizon. Positive = cost.
    """
    fixed = curve.par_rate(tenor_years)
    floating = float(curve.zero(SWAP_FLOAT_RESET_YEARS / 2.0))
    return (fixed - floating) * notional


def convert_fixed_loans_to_floating(
    book: pd.DataFrame, ccy: str, fraction: float, reset_years: float = 0.25
) -> pd.DataFrame:
    """Re-document `fraction` of fixed-rate loan notional in `ccy` as floating (reset_years).

    Total notional is conserved: the fixed contracts shrink by `fraction`, matching floating
    clones are appended.
    """
    if not 0.0 <= fraction <= 1.0:
        raise ValueError("fraction must be in [0, 1]")
    mask = (book["ccy"] == ccy) & book["product"].str.startswith("loan_fixed")
    moved = book[mask].copy()
    moved["notional"] = moved["notional"] * fraction
    moved["product"] = "loan_converted_floating"
    moved["rate_type"] = "floating"
    moved["reset_years"] = reset_years
    moved["next_reset_years"] = reset_years / 2.0
    moved["amort"] = "bullet"
    moved["contract_id"] = moved["contract_id"] + 2 * 10**7
    out = book.copy()
    out.loc[mask, "notional"] = out.loc[mask, "notional"] * (1.0 - fraction)
    return pd.concat([out, moved], ignore_index=True)[COLUMNS]
