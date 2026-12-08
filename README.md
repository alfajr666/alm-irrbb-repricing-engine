# alm-irrbb-repricing-engine

Standardised IRRBB engine for an Indonesian bank under SEOJK 12/SEOJK.03/2018 (cross-checked to BCBS SRP31): 19-bucket repricing ladder, six-scenario dEVE, 12-month dNII, non-maturity-deposit slotting, and a comparison with Bank Central Asia's published IRRBB table. Data cutoff 2026-11-30.

![Python 3.12+](https://img.shields.io/badge/python-3.12%2B-blue)
[![Open in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/alfajr666/alm-irrbb-repricing-engine/blob/main/notebooks/irrbb_repricing_ladder.ipynb)

```bash
pip install -r requirements.txt && pip install -e . --no-deps
python scripts/build_processed.py   # optional: raw -> processed
python scripts/fit_behaviour.py     # optional: refit behavioural parameters (about 1 min)
python scripts/run_pipeline.py      # processed -> outputs/summary.json + figures
pytest -q
```

Layout: `src/alm_irrbb` (engine), `data/raw` (sourced, see `SOURCES.md`), `data/processed`, `outputs/`, `docs/` (METHODOLOGY, DATA_GAPS, DECISIONS, two posts), `notebooks/`.

Calibration caveat: three behavioural parameters per currency are fitted to BCA's own June 2026 IRRBB table, so agreement with it is in-sample. The uncalibrated run (core deposits at SEOJK caps) has the wrong IDR sign; both are reported in `reported_vs_model` in `outputs/summary.json`. Requires Python 3.12 or later.
