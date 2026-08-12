# KPI dormitory allocation simulator

An educational, reproducible simulator for the КПІ residence allocation process. It is **not** an official KPI allocation algorithm. It uses the public settlement ranking page and makes all modelling assumptions explicit.

## Project status

| Area | Status |
| --- | --- |
| Research | ✅ |
| First-wave parser | 🟡 |
| Data validation | ✅ |
| Allocation | ✅ |
| Monte Carlo | ✅ |
| Prediction | ✅ |
| Friend groups | ✅ |
| Web UI | ⬜ |

## Features

- first-wave-only ingestion guard;
- immutable raw-data storage with SHA-256 metadata;
- normalized, anonymised local dataset;
- deterministic allocation, waitlist and quota checks;
- seeded Monte Carlo, personal prediction, friend-group and sensitivity analysis;
- JSON, CSV and HTML reports with FACT / ASSUMPTION / UNKNOWN labels.

## Installation and usage

Requires Python 3.11+ and no third-party packages.

```bash
python main.py research
python main.py scrape --input path/to/first_wave.html
python main.py pipeline --input path/to/first_wave.html
python main.py predict --student-id student_0001 --dorm 7
python main.py web
```

`scrape` accepts a saved, public first-wave HTML page. This deliberate input boundary prevents a changed portal structure from being silently parsed. Personal raw data remain local: `data/raw/` and normalized results are ignored by Git.

`web` starts a local Russian-language dashboard at `http://127.0.0.1:8765`. It searches names only from the local raw first-wave dataset created by `pipeline`; no names are committed or sent to a server.

Local scenario priority changes are stored in `data/local_overrides.json`, which is excluded from Git. They affect the model only and never alter the raw rating page.

## Data sources and model

The source is [KPI student campus ratings](https://settlement.kpi.ua/ratings). On 2026-08-12 the visible UI showed a separate “Хвиля 1” filter; the project never combines it with the “Обидві” view. See `research/` for evidence, assumptions, and unknowns.

The allocation model processes students in published ranking order and tries priorities 1–3 subject to configurable capacity and optional quotas. This is an assumption, not a claim about KPI's internal workflow. Monte Carlo perturbs explicitly unknown capacity and tie-breaker parameters only.

Current local scenario capacities for dormitories №18–20 are based on the values supplied by the user: №18 — 138 men, 111 women, 8 unisex (257 total); №19 — 91 men, 134 women, 40 unisex (265 total); №20 — 60 men, 45 women, 81 unisex (186 total). All other capacities are derived from first-choice demand and are assumptions, not official capacity data.

## Limitations

Published capacity, quota policy, all selection rules, and tie-breakers are not inferred from the rating list. The simulator labels them as assumptions/unknowns. Do not use results as a decision or promise of settlement.

## GitHub development

The repository excludes credentials and personal datasets. Configure a Git remote before pushing; none was present at project initialization.
