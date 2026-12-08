"""Load and validate processed inputs. Local files first, then raw.githubusercontent.com."""

from __future__ import annotations

import io
import json
from dataclasses import dataclass
from pathlib import Path
from urllib.request import urlopen

import pandas as pd

from .curve import Curve, bootstrap_par_curve
from .params import MM_BASIS_DAYS
from .schemas import BalanceLine, Calibration, CurveNode, DisclosedIRRBB, Macro

RAW_BASE = (
    "https://raw.githubusercontent.com/alfajr666/alm-irrbb-repricing-engine/main/data/processed"
)


def default_processed_dir() -> Path:
    return Path(__file__).resolve().parents[2] / "data" / "processed"


def _read_text(name: str, processed_dir: Path | None) -> str:
    base = processed_dir or default_processed_dir()
    local = base / name
    if local.exists():
        return local.read_text()
    with urlopen(f"{RAW_BASE}/{name}", timeout=30) as resp:  # pragma: no cover
        return resp.read().decode()


@dataclass
class Inputs:
    curves: dict
    curve_nodes: pd.DataFrame
    balance_lines: pd.DataFrame
    calibration: Calibration
    macro: Macro
    disclosed: pd.DataFrame
    fitted: dict | None = None


def build_curves(nodes: pd.DataFrame) -> dict:
    curves = {}
    for ccy, grp in nodes.groupby("ccy"):
        curves[ccy] = bootstrap_par_curve(
            grp["tenor_years"].to_numpy(),
            grp["par_yield_dec"].to_numpy(),
            ccy,
            freq=2,
            mm_basis_days=MM_BASIS_DAYS[ccy],
        )
    return curves


def load_inputs(processed_dir: Path | None = None) -> Inputs:
    nodes = pd.read_csv(io.StringIO(_read_text("curve_nodes.csv", processed_dir)))
    for rec in nodes.to_dict("records"):
        CurveNode(**rec)
    lines = pd.read_csv(io.StringIO(_read_text("balance_lines.csv", processed_dir)))
    lines["source_items"] = lines["source_items"].fillna("")
    for rec in lines.to_dict("records"):
        BalanceLine(**rec)
    calib = Calibration(**json.loads(_read_text("calibration.json", processed_dir)))
    macro = Macro(**json.loads(_read_text("macro.json", processed_dir)))
    disclosed = pd.read_csv(io.StringIO(_read_text("disclosed_irrbb.csv", processed_dir)))
    for rec in disclosed.to_dict("records"):
        DisclosedIRRBB(**rec)
    try:
        fitted = json.loads(_read_text("fitted_behaviour.json", processed_dir))
    except Exception:  # noqa: BLE001 - optional file
        fitted = None
    return Inputs(build_curves(nodes), nodes, lines, calib, macro, disclosed, fitted)


def curve_of(curves: dict, ccy: str) -> Curve:
    return curves[ccy]
