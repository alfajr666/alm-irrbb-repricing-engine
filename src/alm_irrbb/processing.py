"""Deterministic transformation of data/raw/ into data/processed/ (no invented numbers).

Every derived quantity is a ratio or sum of sourced raw values; derivations are documented in
docs/METHODOLOGY.md and docs/DECISIONS.md.
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

TENOR_YEARS = {
    "1M": 1 / 12,
    "1.5M": 1.5 / 12,
    "2M": 2 / 12,
    "3M": 0.25,
    "4M": 4 / 12,
    "6M": 0.5,
    "1Y": 1.0,
    "2Y": 2.0,
    "3Y": 3.0,
    "4Y": 4.0,
    "5Y": 5.0,
    "6Y": 6.0,
    "7Y": 7.0,
    "8Y": 8.0,
    "9Y": 9.0,
    "10Y": 10.0,
    "15Y": 15.0,
    "20Y": 20.0,
    "25Y": 25.0,
    "30Y": 30.0,
}

BOND_ITEMS = {
    "sec_govt_sukuk": [
        "sec_ac_govbond_recap",
        "sec_ac_govbond_non_recap",
        "sec_ac_sukuk",
        "sec_fvoci_govbond_non_recap",
        "sec_fvoci_bi_sukuk",
        "sec_fvoci_sukuk",
    ],
    "sec_corporate": ["sec_ac_corporate_bonds", "sec_fvoci_corporate_bonds"],
    "sec_bi": ["sec_ac_bi_securities", "sec_fvoci_bi_securities"],
    "sec_money_market": ["sec_ac_money_market"],
}
EXCLUDED_SECURITIES = [
    "sec_ac_mutual_fund",
    "sec_fvoci_mutual_fund",
    "sec_fvoci_shares",
    "sec_ac_others",
    "sec_fvoci_others",
]


def curve_nodes(raw: Path) -> pd.DataFrame:
    ust = pd.read_csv(raw / "ust_par_yields_2026-11-30.csv").iloc[0]
    rows = []
    for col in ust.index:
        if col == "date":
            continue
        rows.append(
            {
                "ccy": "USD",
                "tenor_years": TENOR_YEARS[col if col.endswith("M") else col],
                "par_yield_dec": float(ust[col]) / 100.0,
                "as_of": str(ust["date"]),
                "source_ref": "ust_par_yields_2026-11-30.csv",
            }
        )
    idr = pd.read_csv(raw / "idr_curve_nodes_2026-11-30.csv")
    for r in idr.itertuples():
        rows.append(
            {
                "ccy": "IDR",
                "tenor_years": TENOR_YEARS[r.tenor],
                "par_yield_dec": r.yield_pct / 100.0,
                "as_of": r.as_of,
                "source_ref": "idr_curve_nodes_2026-11-30.csv:" + r.node_type,
            }
        )
    return pd.DataFrame(rows).sort_values(["ccy", "tenor_years"]).reset_index(drop=True)


def _bs(raw: Path) -> pd.DataFrame:
    return pd.read_csv(raw / "bca_balance_sheet_2026-09-30.csv")


def _amt(bs: pd.DataFrame, item: str, ccy: str = "all") -> float:
    sel = bs[(bs["item"] == item) & (bs["currency"] == ccy)]
    if len(sel) != 1:
        raise KeyError(f"{item}/{ccy}: expected exactly one row, got {len(sel)}")
    return float(sel["amount_idr_mn"].iloc[0]) / 1000.0  # IDR mn -> IDR bn


def balance_lines(raw: Path) -> pd.DataFrame:
    """Interest-rate-sensitive banking-book lines in IDR bn (USD lines in IDR bn equivalent)."""
    bs = _bs(raw)
    rows = []

    def add(key, ccy, side, amount, src):
        rows.append(
            {"key": key, "ccy": ccy, "side": side, "amount_idr_bn": amount, "source_items": src}
        )

    add("loans_idr", "IDR", "A", _amt(bs, "loans_gross", "IDR"), "Note 12 gross loans, Rupiah")
    add("loans_usd", "USD", "A", _amt(bs, "loans_gross", "FX"), "Note 12 gross loans, FX")

    bond_cat = {k: sum(_amt(bs, i) for i in v) for k, v in BOND_ITEMS.items()}
    bond_total = sum(bond_cat.values())
    sec_fx = _amt(bs, "investment_securities_by_currency", "FX")
    idr_share = (bond_total - sec_fx) / bond_total
    for k, v in bond_cat.items():
        add(k + "_idr", "IDR", "A", v * idr_share, f"Note 14 {k} scaled to the Rupiah share")
    add("sec_usd", "USD", "A", sec_fx, "Note 14 investment securities, FX")
    add("resale_idr", "IDR", "A", _amt(bs, "securities_purchased_under_resale_agreements"), "")

    pool_total = (
        _amt(bs, "placements_bi_and_other_banks")
        + _amt(bs, "current_account_bank_indonesia")
        + _amt(bs, "current_account_other_banks")
    )
    fx_liab = sum(_amt(bs, i, "FX") for i in ("giro", "tabungan_savings", "time_deposits"))
    usd_pool = fx_liab - _amt(bs, "loans_gross", "FX") - sec_fx
    add("liquid_pool_usd", "USD", "A", usd_pool, "plug: FX deposits - FX loans - FX securities")
    add("liquid_pool_idr", "IDR", "A", pool_total - usd_pool, "pool total less USD plug")

    for key, item in (("giro", "giro"), ("savings", "tabungan_savings"), ("td", "time_deposits")):
        add(key + "_idr", "IDR", "L", _amt(bs, item, "IDR"), f"Note 19a {item}, Rupiah")
        add(key + "_usd", "USD", "L", _amt(bs, item, "FX"), f"Note 19a {item}, FX")
    add("deposits_other_banks_idr", "IDR", "L", _amt(bs, "deposits_from_other_banks"), "")
    add("repo_idr", "IDR", "L", _amt(bs, "securities_sold_under_repurchase_agreements"), "")
    add("borrowings_idr", "IDR", "L", _amt(bs, "borrowings"), "")
    add(
        "debt_issued_idr",
        "IDR",
        "L",
        _amt(bs, "debt_securities_issued") + _amt(bs, "subordinated_bonds"),
        "debt securities issued + subordinated bonds",
    )
    return pd.DataFrame(rows)


def _bands_from_shares(edges, values):
    total = sum(values)
    return [
        {"lo_years": lo, "hi_years": hi, "weight": v / total} for (lo, hi), v in zip(edges, values)
    ]


def calibration(raw: Path) -> dict:
    bs = _bs(raw)
    rp = pd.read_csv(raw / "bca_repricing_and_maturity_2026-09-30.csv")

    def rpv(table, side, band):
        sel = rp[(rp["table"] == table) & (rp["side"] == side) & (rp["band"] == band)]
        return float(sel["amount_idr_mn"].iloc[0])

    fixed_assets = sum(
        rpv("repricing_gap", "asset", b) for b in ("fixed_le_3m", "fixed_3m_1y", "fixed_gt_1y")
    )
    securities = _amt(bs, "investment_securities") + _amt(bs, "financial_assets_fvtpl")
    gross_loans = _amt(bs, "loans_gross_total")
    fixed_loan_share = (fixed_assets / 1000.0 - securities) / gross_loans
    bullet = (_amt(bs, "loans_working_capital") + _amt(bs, "loans_credit_card")) / gross_loans
    fl_3m = rpv("repricing_gap", "asset", "floating_le_3m")
    fl_1y = rpv("repricing_gap", "asset", "floating_3m_1y")
    share_le3m = fl_3m / (fl_3m + fl_1y)
    # p + (1 - p) * 0.25 = share_le3m  (12m resets: a quarter of them fall inside 3m)
    reset_3m_w = (share_le3m - 0.25) / 0.75
    lm = [rpv("loan_maturity", "asset", b) for b in ("le_1m", "1m_3m", "3m_1y", "1y_5y", "gt_5y")]
    loan_edges = [(1 / 365, 1 / 12), (1 / 12, 0.25), (0.25, 1.0), (1.0, 5.0), (5.0, 20.0)]
    t_le3 = rpv("repricing_gap", "liability", "fixed_le_3m")
    t_3m1 = rpv("repricing_gap", "liability", "fixed_3m_1y")
    t_gt1 = rpv("repricing_gap", "liability", "fixed_gt_1y")
    td_edges = [(1 / 365, 0.25), (0.25, 1.0), (1.0, 5.0)]
    fb = {b: rpv("repricing_gap", "asset", "fixed_" + b) for b in ("le_3m", "3m_1y", "gt_1y")}
    fb_total = sum(fb.values())
    fl_share = {
        "floating_le_3m": fl_3m / (fl_3m + fl_1y),
        "floating_3m_1y": fl_1y / (fl_3m + fl_1y),
    }
    return {
        "fixed_asset_band_shares": {k: v / fb_total for k, v in fb.items()},
        "floating_asset_band_shares": fl_share,
        "fixed_share_of_interest_bearing_assets": fb_total / (fb_total + fl_3m + fl_1y),
        "fixed_loan_share": fixed_loan_share,
        "loan_bullet_share": bullet,
        "floating_reset_3m_weight": reset_3m_w,
        "loan_maturity_bands": _bands_from_shares(loan_edges, lm),
        "td_maturity_bands": _bands_from_shares(td_edges, [t_le3, t_3m1, t_gt1]),
    }


def macro(raw: Path, lines: pd.DataFrame) -> dict:
    fx = pd.read_csv(raw / "bi_policy_and_fx.csv")
    jis = fx[(fx["item"] == "JISDOR_USDIDR") & (fx["as_of"] == "2026-11-30")]["value"].iloc[0]
    bi = fx[fx["item"] == "BI_Rate"]["value"].iloc[0] / 100.0
    t1 = pd.read_csv(raw / "bca_tier1_capital.csv")

    def tier1(as_of):
        sel = t1[(t1["entity"] == "Consolidated") & (t1["as_of"] == as_of)]
        return float(sel["tier1_idr_mn"].iloc[0]) / 1000.0

    pool = lines.set_index("key")["amount_idr_bn"]
    return {
        "as_of": "2026-11-30",
        "jisdor_idr_per_usd": float(jis),
        "bi_rate_dec": float(bi),
        "tier1_idr_bn": tier1("2026-09-30"),
        "tier1_idr_bn_2026_06_30": tier1("2026-06-30"),
        "usd_liquid_pool_idr_bn": float(pool["liquid_pool_usd"]),
        "idr_liquid_pool_idr_bn": float(pool["liquid_pool_idr"]),
    }


def disclosed_irrbb(raw: Path) -> pd.DataFrame:
    d = pd.read_csv(raw / "bca_irrbb_2026-06-30.csv")
    out = d.rename(columns={"currency_block": "currency_block"}).copy()
    out["value_loss_positive_idr_bn"] = out["value_30jun2026_idr_mn"] / 1000.0
    return out[["entity", "currency_block", "measure", "scenario", "value_loss_positive_idr_bn"]]


def build_all(raw: Path, processed: Path) -> None:
    processed.mkdir(parents=True, exist_ok=True)
    curve_nodes(raw).to_csv(processed / "curve_nodes.csv", index=False)
    lines = balance_lines(raw)
    lines.to_csv(processed / "balance_lines.csv", index=False)
    (processed / "calibration.json").write_text(json.dumps(calibration(raw), indent=2) + "\n")
    (processed / "macro.json").write_text(json.dumps(macro(raw, lines), indent=2) + "\n")
    disclosed_irrbb(raw).to_csv(processed / "disclosed_irrbb.csv", index=False)
