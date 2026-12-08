"""Export JSON Schemas of the pydantic models to data/schemas/."""

import json
from pathlib import Path

from alm_irrbb import schemas

OUT = Path(__file__).resolve().parents[1] / "data" / "schemas"

if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for name in ("CurveNode", "BalanceLine", "Calibration", "Macro", "DisclosedIRRBB"):
        model = getattr(schemas, name)
        (OUT / f"{name}.schema.json").write_text(json.dumps(model.model_json_schema(), indent=2))
