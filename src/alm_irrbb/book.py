"""Turn sourced balance-sheet lines into product specs and a synthetic contract book.

Fixed-rate asset repricing is anchored band by band to BCA's disclosed repricing gap table
(2026-09-30). Only the maturity shape of securities beyond one year is free (upper bound h).
"""

from __future__ import annotations

import pandas as pd

from .portfolio import ProductSpec

DEFAULT_BOND_UPPER_YEARS = 10.0
MONEY_MARKET_YEARS = (1.0 / 365.0, 0.25)
RESALE_YEARS = (1.0 / 365.0, 1.0 / 12.0)
REPO_YEARS = (1.0 / 12.0, 0.25)
DEBT_YEARS = (3.0, 7.0)
BORROWINGS_RESET_YEARS = 0.5
OTHER_BANK_RESET_YEARS = 1.0 / 12.0
OVERNIGHT_RESET_YEARS = 1.0 / 365.0
BOND_BANDS = {
    "le_3m": (1.0 / 365.0, 0.25),
    "3m_1y": (0.25, 1.0),
}

NMD_MAP = {
    # Giro (demand deposits) are treated as wholesale; tabungan (savings) as retail transactional.
    "giro": "wholesale",
    "savings": "retail_transactional",
}


def to_native(amount_idr_bn: float, ccy: str, jisdor: float) -> float:
    """IDR bn -> native units (IDR bn, or USD mn for USD lines)."""
    return amount_idr_bn if ccy == "IDR" else amount_idr_bn * 1000.0 / jisdor


def _bands(calib_bands):
    return tuple((b.lo_years, b.hi_years, b.weight) for b in calib_bands)


def _loan_band_shares(calib):
    w = [b.weight for b in calib.loan_maturity_bands]
    return {"le_3m": w[0] + w[1], "3m_1y": w[2], "gt_1y": w[3] + w[4]}


def security_band_amounts(
    calib, fixed_loans: float, other_fixed_le3m: float, securities: float
) -> dict:
    """Split securities across repricing bands so total fixed assets follow the disclosed shares.

    target_k = shares_k * (fixed loans + other fixed + securities); residual after loans and other
    fixed items is rescaled to the securities total. Returns {band: amount}.
    """
    shares = calib.fixed_asset_band_shares
    ls = _loan_band_shares(calib)
    total = fixed_loans + other_fixed_le3m + securities
    resid = {}
    for k in ("le_3m", "3m_1y", "gt_1y"):
        r = shares[k] * total - fixed_loans * ls[k] - (other_fixed_le3m if k == "le_3m" else 0.0)
        resid[k] = max(r, 0.0)
    scale = securities / sum(resid.values())
    return {k: v * scale for k, v in resid.items()}


def build_specs(
    lines: pd.DataFrame,
    calib,
    jisdor: float,
    scale: float = 1.0,
    fixed_loan_share: float | None = None,
    bond_upper_years: dict | float | None = None,
    n_scale: float = 1.0,
    casa_to_td_shift: float = 0.0,
) -> list:
    """Product specs. scale multiplies every line (fictional-bank scaling); n_scale the counts.

    bond_upper_years: upper residual maturity (years) of securities beyond one year, per currency
    (dict) or global (float). Securities up to one year follow the disclosed repricing bands.
    """
    f = calib.fixed_loan_share if fixed_loan_share is None else fixed_loan_share
    p3m = calib.floating_reset_3m_weight
    resets = ((0.25, p3m), (1.0, 1.0 - p3m))
    loan_bands = _bands(calib.loan_maturity_bands)
    td_bands = _bands(calib.td_maturity_bands)
    if not isinstance(bond_upper_years, dict):
        v = DEFAULT_BOND_UPPER_YEARS if bond_upper_years is None else bond_upper_years
        bond_upper_years = {"IDR": v, "USD": v}
    amt_of = {r.key: to_native(r.amount_idr_bn, r.ccy, jisdor) * scale for r in lines.itertuples()}
    specs = []

    def n(x):
        return max(3, int(round(x * n_scale)))

    # Securities: pool per currency (IDR: govt+sukuk, corporate, SRBI; USD: sec_usd).
    sec_keys = {
        "IDR": [k for k in amt_of if k.startswith(("sec_govt", "sec_corporate", "sec_bi"))],
        "USD": ["sec_usd"],
    }
    for ccy in ("IDR", "USD"):
        loans = amt_of["loans_idr" if ccy == "IDR" else "loans_usd"]
        other = 0.0
        if ccy == "IDR":
            other = amt_of["resale_idr"] + amt_of["sec_money_market_idr"]
        sec_total = sum(amt_of[k] for k in sec_keys[ccy])
        bands = security_band_amounts(calib, loans * f, other, sec_total)
        for band, amount in bands.items():
            lo, hi = BOND_BANDS.get(band, (1.0, bond_upper_years[ccy]))
            specs.append(
                ProductSpec(
                    ccy, f"sec_bonds_{band}", "A", "fixed", amount, n(250), ((lo, hi, 1.0),)
                )
            )

    for r in lines.itertuples(index=False):
        amt = amt_of[r.key]
        k, ccy = r.key, r.ccy
        if k.startswith("loans_"):
            specs.append(
                ProductSpec(
                    ccy,
                    "loan_floating",
                    "A",
                    "floating",
                    amt * (1 - f),
                    n(1500),
                    loan_bands,
                    resets,
                )
            )
            b = calib.loan_bullet_share
            specs.append(
                ProductSpec(
                    ccy,
                    "loan_fixed_bullet",
                    "A",
                    "fixed",
                    amt * f * b,
                    n(500),
                    loan_bands,
                    amort="bullet",
                )
            )
            specs.append(
                ProductSpec(
                    ccy,
                    "loan_fixed_amortising",
                    "A",
                    "fixed",
                    amt * f * (1 - b),
                    n(500),
                    loan_bands,
                    amort="linear",
                )
            )
        elif k.startswith(("sec_govt", "sec_corporate", "sec_bi", "sec_usd")):
            continue  # handled by the band-anchored securities pool
        elif k.startswith("sec_money"):
            specs.append(
                ProductSpec(
                    ccy, "sec_money_market", "A", "fixed", amt, n(20), ((*MONEY_MARKET_YEARS, 1.0),)
                )
            )
        elif k == "resale_idr":
            specs.append(
                ProductSpec(ccy, "resale", "A", "fixed", amt, n(20), ((*RESALE_YEARS, 1.0),))
            )
        elif k.startswith("liquid_pool"):
            specs.append(
                ProductSpec(
                    ccy,
                    "liquid_placements",
                    "A",
                    "floating",
                    amt,
                    n(60),
                    ((1.0, 2.0, 1.0),),
                    ((OVERNIGHT_RESET_YEARS, 1.0),),
                )
            )
        elif k.startswith("giro") or k.startswith("savings"):
            cat = NMD_MAP[k.split("_")[0]]
            keep = amt * (1.0 - casa_to_td_shift)
            specs.append(
                ProductSpec(ccy, k.split("_")[0], "L", "nmd", keep, n(1000), nmd_category=cat)
            )
            if casa_to_td_shift > 0:
                specs.append(
                    ProductSpec(
                        ccy,
                        "time_deposit_shifted",
                        "L",
                        "fixed",
                        amt * casa_to_td_shift,
                        n(300),
                        td_bands,
                    )
                )
        elif k.startswith("td_"):
            specs.append(ProductSpec(ccy, "time_deposit", "L", "fixed", amt, n(600), td_bands))
        elif k == "deposits_other_banks_idr":
            specs.append(
                ProductSpec(
                    ccy,
                    "deposits_other_banks",
                    "L",
                    "floating",
                    amt,
                    n(10),
                    ((1.0, 2.0, 1.0),),
                    ((OTHER_BANK_RESET_YEARS, 1.0),),
                )
            )
        elif k == "repo_idr":
            specs.append(ProductSpec(ccy, "repo", "L", "fixed", amt, n(10), ((*REPO_YEARS, 1.0),)))
        elif k == "borrowings_idr":
            specs.append(
                ProductSpec(
                    ccy,
                    "borrowings",
                    "L",
                    "floating",
                    amt,
                    n(10),
                    ((1.0, 5.0, 1.0),),
                    ((BORROWINGS_RESET_YEARS, 1.0),),
                )
            )
        elif k == "debt_issued_idr":
            specs.append(
                ProductSpec(ccy, "debt_issued", "L", "fixed", amt, n(10), ((*DEBT_YEARS, 1.0),))
            )
        else:  # pragma: no cover
            raise KeyError(f"unmapped balance line {k}")
    return specs
