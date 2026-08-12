from __future__ import annotations

import argparse, json
from pathlib import Path
from app.analytics import friend_summary, monte_carlo, scenario_capacities
from app.allocation import AllocationConfig, allocate
from app.reports import write_reports
from app.scraper import parse_first_wave_html
from app.storage import load_normalized, write_raw_and_normalized
from app.validation import validate_students
from app.web import run_dashboard

ROOT = Path(__file__).resolve().parent
SOURCE_URL = "https://settlement.kpi.ua/ratings"


def ingest(input_path: str) -> list:
    path = Path(input_path)
    if not path.is_file():
        raise SystemExit(
            f"Input file not found: {path}\n"
            "Save the KPI ratings page after selecting 'Хвиля 1', then pass its real path.\n"
            "Example: python main.py pipeline --input .\\first_wave.html"
        )
    source = path.read_text(encoding="utf-8")
    students = parse_first_wave_html(source); validate_students(students)
    metadata = write_raw_and_normalized(ROOT, source, students, SOURCE_URL)
    print(json.dumps(metadata, ensure_ascii=False, indent=2))
    return students


def simulation(students: list, runs: int, seed: int) -> dict:
    capacities = scenario_capacities(students)
    allocations = allocate(students, AllocationConfig(capacities))
    mc = monte_carlo(students, capacities, runs, seed)
    return {"disclaimer": "ASSUMPTION: this is not the official KPI allocation algorithm.", "wave": "first",
            "students": len(students), "capacities": capacities,
            "allocated": sum(item.dormitory is not None for item in allocations),
            "waitlist": sum(item.dormitory is None for item in allocations), "monte_carlo": mc}


def main() -> None:
    parser = argparse.ArgumentParser(description="Transparent KPI first-wave settlement simulation")
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("scrape", "pipeline"):
        cmd = sub.add_parser(name); cmd.add_argument("--input", required=True, help="Saved rendered HTML with Хвиля 1 selected")
        cmd.add_argument("--runs", type=int, default=1000); cmd.add_argument("--seed", type=int, default=42)
    sub.add_parser("research")
    predict = sub.add_parser("predict"); predict.add_argument("--student-id", required=True); predict.add_argument("--dorm", type=int, required=True); predict.add_argument("--runs", type=int, default=1000); predict.add_argument("--seed", type=int, default=42)
    friends = sub.add_parser("friends"); friends.add_argument("--ids", nargs="+", required=True); friends.add_argument("--dorm", type=int); friends.add_argument("--runs", type=int, default=1000); friends.add_argument("--seed", type=int, default=42)
    web = sub.add_parser("web", help="Open the local Russian-language dashboard")
    web.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    if args.command == "research": print((ROOT / "research" / "first_wave.md").read_text(encoding="utf-8")); return
    if args.command == "web": run_dashboard(ROOT, args.port); return
    students = ingest(args.input) if args.command in {"scrape", "pipeline"} else load_normalized(ROOT)
    if args.command == "scrape": return
    result = simulation(students, args.runs, args.seed)
    if args.command == "predict":
        result = result["monte_carlo"]["outcomes"].get(args.student_id, {})
        result["desired_dorm_probability"] = result.get("dorm_probabilities", {}).get(str(args.dorm), 0)
    elif args.command == "friends": result = friend_summary(result["monte_carlo"], args.ids, args.dorm)
    write_reports(ROOT, result)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__": main()
