"""Rebuild data/processed/ from data/raw/ (deterministic)."""

from pathlib import Path

from alm_irrbb.processing import build_all

ROOT = Path(__file__).resolve().parents[1]

if __name__ == "__main__":
    build_all(ROOT / "data" / "raw", ROOT / "data" / "processed")
    print("processed data written to", ROOT / "data" / "processed")
