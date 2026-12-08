"""One command: data/processed -> outputs/summary.json + outputs/figures/."""

import json
from pathlib import Path

from alm_irrbb.data_io import load_inputs
from alm_irrbb.pipeline import build_summary
from alm_irrbb.reporting import all_figures, export

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    summary = build_summary(load_inputs(ROOT / "data" / "processed"))
    out = ROOT / "outputs"
    out.mkdir(exist_ok=True)
    (out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    written = export(all_figures(summary), out / "figures")
    print("wrote", out / "summary.json")
    print(f"wrote {len(written)} figure files")


if __name__ == "__main__":
    main()
