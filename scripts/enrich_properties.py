"""Attach source facts and recorded sales; do not add predictors or invent history."""

from pathlib import Path
import json
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def run():
    source = pd.read_csv(ROOT / "data/raw/AmesHousing.csv").astype(object)
    source = source.where(pd.notna(source), None)
    rows = {str(int(row["Order"])): row for row in source.to_dict("records")}
    # Each PID occurs once in this source, so only one recorded sale is available.
    assert source["PID"].nunique() == len(source)
    path = ROOT / "data/processed/dashboard.json"
    data = json.loads(path.read_text())
    for record in data["records"]:
        facts = rows[record["id"]]
        record["property"] = {
            "parcel_id": str(int(facts["PID"])),
            "location": "Ames, Iowa, USA",
            "sale_history": [
                {
                    "year": int(facts["Yr Sold"]),
                    "month": int(facts["Mo Sold"]),
                    "price": float(facts["SalePrice"]),
                    "sale_type": facts["Sale Type"],
                    "sale_condition": facts["Sale Condition"],
                }
            ],
            "facts": facts,
        }
    data["meta"]["interface_model"] = "ridge"
    data["meta"]["property_note"] = (
        "Source property facts only. Exact address, owners and complete purchase history"
        " are not supplied; each property has one recorded sale."
    )
    for path in [
        ROOT / "data/processed/dashboard.json",
        ROOT / "dist/data/dashboard.json",
    ]:
        path.write_text(json.dumps(data, separators=(",", ":"), allow_nan=False) + "\n")
    print(
        f'Enriched {len(data["records"])} property profiles; one source sale per PID;'
        " interface model: Ridge"
    )


if __name__ == "__main__":
    run()
