"""Fit behavioural parameters to BCA's disclosed IRRBB (slow, about a minute per currency).

Writes data/processed/fitted_behaviour.json, which the pipeline reads.
"""

import json
from pathlib import Path

from alm_irrbb.data_io import load_inputs
from alm_irrbb.fit import fit_currency

ROOT = Path(__file__).resolve().parents[1]

if __name__ == "__main__":
    inputs = load_inputs(ROOT / "data" / "processed")
    out = {
        "targets": "BCA consolidated IRRBB 2026-06-30 (loss-positive); "
        "data/raw/bca_irrbb_2026-06-30.csv",
        "book_date": "2026-09-30",
    }
    for ccy in ("IDR", "USD"):
        out[ccy] = fit_currency(inputs, ccy)
        print(ccy, {k: v for k, v in out[ccy].items() if k != "rows"})
    (ROOT / "data" / "processed" / "fitted_behaviour.json").write_text(
        json.dumps(out, indent=2) + "\n"
    )
