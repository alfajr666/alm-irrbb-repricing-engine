"""Plotly figures built from the summary dict (no engine calls)."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from .params import SCENARIOS

BLUE = "#2166ac"
ORANGE = "#d6604d"
GREY = "#6b6b6b"
TEMPLATE = "plotly_white"
LABEL = {
    "parallel_up": "Parallel up",
    "parallel_down": "Parallel down",
    "steepener": "Steepener",
    "flattener": "Flattener",
    "short_up": "Short up",
    "short_down": "Short down",
}


def _unit(ccy: str) -> str:
    return "IDR bn" if ccy == "IDR" else "USD mn"


def fig_gap(summary: dict, ccy: str) -> go.Figure:
    df = pd.DataFrame(summary["repricing_gap"][ccy])
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_bar(x=df["bucket"], y=df["assets"], name="Assets", marker_color=BLUE, opacity=0.85)
    fig.add_bar(
        x=df["bucket"], y=-df["liabilities"], name="Liabilities", marker_color=ORANGE, opacity=0.85
    )
    fig.add_scatter(
        x=df["bucket"],
        y=df["cumulative_gap"],
        name="Cumulative gap",
        mode="lines+markers",
        line=dict(color="black", width=2),
        secondary_y=True,
    )
    fig.update_layout(
        title=f"{ccy} repricing ladder by SEOJK time bucket ({_unit(ccy)})",
        barmode="relative",
        template=TEMPLATE,
        legend=dict(orientation="h", y=-0.3),
        xaxis_title="Time bucket",
    )
    fig.update_yaxes(title_text=f"Assets / (liabilities), {_unit(ccy)}", secondary_y=False)
    fig.update_yaxes(title_text=f"Cumulative gap, {_unit(ccy)}", secondary_y=True)
    return fig


def fig_delta_eve(summary: dict) -> go.Figure:
    fig = go.Figure()
    for ccy, color in (("IDR", BLUE), ("USD", ORANGE)):
        vals = [summary["delta_eve"][ccy][s]["value_idr_bn"] for s in SCENARIOS]
        fig.add_bar(x=[LABEL[s] for s in SCENARIOS], y=vals, name=ccy, marker_color=color)
    fig.update_layout(
        title="dEVE by scenario (IDR bn; negative = loss)",
        barmode="group",
        template=TEMPLATE,
        yaxis_title="IDR bn",
    )
    return fig


def fig_delta_eve_heatmap(summary: dict) -> go.Figure:
    z = [
        [summary["delta_eve"][c][s]["pct_of_tier1"] * 100 for s in SCENARIOS]
        for c in ("IDR", "USD")
    ]
    fig = go.Figure(
        go.Heatmap(
            z=z,
            x=[LABEL[s] for s in SCENARIOS],
            y=["IDR", "USD"],
            colorscale="RdBu",
            zmid=0,
            text=[[f"{v:.2f}%" for v in row] for row in z],
            texttemplate="%{text}",
            colorbar=dict(title="% of Tier 1"),
        )
    )
    fig.update_layout(title="dEVE as % of Tier 1 (negative = loss)", template=TEMPLATE)
    return fig


def fig_delta_nii(summary: dict) -> go.Figure:
    fig = go.Figure()
    for ccy, color in (("IDR", BLUE), ("USD", ORANGE)):
        vals = [
            summary["delta_nii_12m"][ccy][s]["value_idr_bn"]
            for s in ("parallel_up", "parallel_down")
        ]
        fig.add_bar(x=["Parallel up", "Parallel down"], y=vals, name=ccy, marker_color=color)
    fig.update_layout(
        title="12-month dNII, constant balance sheet (IDR bn; negative = loss)",
        barmode="group",
        template=TEMPLATE,
        yaxis_title="IDR bn",
    )
    return fig


def fig_reported_vs_model(summary: dict) -> go.Figure:
    rv = summary["reported_vs_model"]
    rows = [r for r in rv["rows"] if r["measure"] == "EVE"]
    unc = [r for r in rv["uncalibrated_regulatory_max_nmd"]["rows"] if r["measure"] == "EVE"]
    fig = make_subplots(rows=1, cols=2, subplot_titles=("IDR", "USD"), shared_yaxes=False)
    for i, ccy in enumerate(("IDR", "USD"), start=1):
        sub = [r for r in rows if r["currency"] == ccy]
        sub_u = [r for r in unc if r["currency"] == ccy]
        x = [LABEL[r["scenario"]] for r in sub]
        series = (
            ("BCA reported", [r["reported_loss_positive_idr_bn"] for r in sub], GREY),
            ("Engine, calibrated", [r["model_loss_positive_idr_bn"] for r in sub], BLUE),
            ("Engine, NMD at caps", [r["model_loss_positive_idr_bn"] for r in sub_u], ORANGE),
        )
        for name, y, color in series:
            fig.add_bar(x=x, y=y, name=name, marker_color=color, showlegend=(i == 1), row=1, col=i)
    fig.update_layout(
        title="EVE: reported vs engine (IDR bn; positive = loss)",
        barmode="group",
        template=TEMPLATE,
    )
    return fig


def fig_mitigants(summary: dict) -> go.Figure:
    case = summary["case_40bps"]
    labels = ["Before", "Pay-fixed IRS", "Loan conversion", "Both"]
    keys = ["before", "after_irs", "after_conversion", "after_both"]
    fig = make_subplots(
        rows=1,
        cols=2,
        subplot_titles=("NIM change, bps of earning assets", "Worst dEVE loss, % Tier 1"),
    )
    fig.add_bar(
        x=labels,
        y=[case[k]["nim_change_bps"] for k in keys],
        marker_color=BLUE,
        showlegend=False,
        row=1,
        col=1,
    )
    fig.add_bar(
        x=labels,
        y=[case[k]["worst_loss_pct_tier1"] * 100 for k in keys],
        marker_color=ORANGE,
        showlegend=False,
        row=1,
        col=2,
    )
    fig.add_hline(
        y=15,
        line_dash="dash",
        line_color=GREY,
        row=1,
        col=2,
        annotation_text="15% outlier threshold",
    )
    fig.update_layout(
        title=f"Fictional bank: {case['hike_bp']:.0f} bp hike, before and after mitigants",
        template=TEMPLATE,
    )
    return fig


def all_figures(summary: dict) -> dict:
    return {
        "repricing_gap_idr": fig_gap(summary, "IDR"),
        "repricing_gap_usd": fig_gap(summary, "USD"),
        "delta_eve_by_scenario": fig_delta_eve(summary),
        "delta_eve_heatmap": fig_delta_eve_heatmap(summary),
        "delta_nii": fig_delta_nii(summary),
        "reported_vs_model": fig_reported_vs_model(summary),
        "mitigants_before_after": fig_mitigants(summary),
    }


def export(figures: dict, outdir: Path) -> list:
    """Write HTML for every figure; also PNG when kaleido and a browser are available."""
    outdir.mkdir(parents=True, exist_ok=True)
    written = []
    for name, fig in figures.items():
        path = outdir / f"{name}.html"
        fig.write_html(path, include_plotlyjs="cdn")
        written.append(str(path))
        try:
            fig.write_image(outdir / f"{name}.png", width=1100, height=550, scale=2)
            written.append(str(outdir / f"{name}.png"))
        except Exception:  # noqa: BLE001 - PNG export is optional
            pass
    return written
