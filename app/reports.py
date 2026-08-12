from __future__ import annotations

import csv, json
from pathlib import Path


def write_reports(root: Path, payload: dict) -> None:
    destination = root / "results"; destination.mkdir(exist_ok=True)
    (destination / "final_report.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    rows = [{"key": key, "value": json.dumps(value, ensure_ascii=False) if isinstance(value, (dict, list)) else value} for key, value in payload.items()]
    with (destination / "final_report.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=["key", "value"]); writer.writeheader(); writer.writerows(rows)
    html = "".join(f"<tr><th>{key}</th><td><pre>{json.dumps(value, ensure_ascii=False, indent=2)}</pre></td></tr>" for key, value in payload.items())
    (destination / "final_report.html").write_text(f"<!doctype html><meta charset='utf-8'><title>KPI simulation report</title><h1>KPI simulation report</h1><p>Simulation, not an official KPI result.</p><table>{html}</table>", encoding="utf-8")
