from __future__ import annotations

import random
from collections import Counter
from dataclasses import asdict
from .allocation import AllocationConfig, allocate
from .models import Student


SCENARIO_GENDER_CAPACITIES = {
    3: {"Ч": 9, "Ж": 1, "unisex": 11},
    4: {"Ч": 72, "Ж": 15, "unisex": 82},
    6: {"Ч": 22, "Ж": 8, "unisex": 19},
    7: {"Ч": 142, "Ж": 11, "unisex": 10},
    8: {"Ч": 142, "Ж": 11, "unisex": 10},
    11: {"Ч": 6, "Ж": 7, "unisex": 45},
    12: {"Ч": 13, "Ж": 12, "unisex": 47},
    13: {"Ч": 22, "Ж": 14, "unisex": 103},
    14: {"Ч": 15, "Ж": 32, "unisex": 59},
    15: {"Ч": 58, "Ж": 69, "unisex": 0},
    16: {"Ч": 110, "Ж": 101, "unisex": 79},
    17: {"Ч": 2, "Ж": 1, "unisex": 1},
    18: {"Ч": 138, "Ж": 111, "unisex": 8},
    19: {"Ч": 91, "Ж": 134, "unisex": 40},
    20: {"Ч": 60, "Ж": 45, "unisex": 81},
}

# Unisex places are deliberately excluded from the current scenario.
SCENARIO_CAPACITY_OVERRIDES = {
    dorm: values["Ч"] + values["Ж"] for dorm, values in SCENARIO_GENDER_CAPACITIES.items()
}


def scenario_capacities(students: list[Student], fill_ratio: float = .40) -> dict[int, int]:
    """ASSUMPTION: derived demand except for explicit local scenario overrides."""
    demand = Counter(s.priorities[0].dormitory for s in students if s.priorities)
    capacities = {dorm: max(1, round(count * fill_ratio)) for dorm, count in demand.items()}
    capacities.update(SCENARIO_CAPACITY_OVERRIDES)
    return capacities


def monte_carlo(students: list[Student], base: dict[int, int], runs: int, seed: int) -> dict[str, object]:
    rng = random.Random(seed)
    outcomes: dict[str, Counter[int | None]] = {s.student_id: Counter() for s in students}
    for _ in range(runs):
        capacities = {dorm: max(0, count + rng.choice((-1, 0, 0, 1))) for dorm, count in base.items()}
        tied = sorted(students, key=lambda s: (s.rating_position, rng.random()))
        for item in allocate(tied, AllocationConfig(capacities)):
            outcomes[item.student_id][item.dormitory] += 1
    return {"runs": runs, "seed": seed, "outcomes": {
        sid: {"any_dorm_probability": round((runs - counts.get(None, 0)) / runs, 4),
              "dorm_probabilities": {str(dorm): round(n / runs, 4) for dorm, n in counts.items() if dorm is not None}}
        for sid, counts in outcomes.items()
    }}


def friend_summary(mc: dict[str, object], friend_ids: list[str], desired_dorm: int | None = None) -> dict[str, object]:
    rows = mc["outcomes"]
    if not friend_ids or any(friend not in rows for friend in friend_ids):
        raise ValueError("Every friend_id must exist in simulation results")
    # Independence is explicitly an assumption; exact joint trials are not retained in compact output.
    any_prob = 1.0
    same_candidates: set[str] | None = None
    desired_prob = 1.0
    for friend in friend_ids:
        row = rows[friend]
        any_prob *= row["any_dorm_probability"]
        dorms = set(row["dorm_probabilities"])
        same_candidates = dorms if same_candidates is None else same_candidates & dorms
        if desired_dorm is not None:
            desired_prob *= row["dorm_probabilities"].get(str(desired_dorm), 0)
    same = max((min(rows[f]["dorm_probabilities"].get(d, 0) for f in friend_ids) for d in same_candidates or set()), default=0)
    return {"assumption": "independent marginal probabilities", "all_get_any_dorm": round(any_prob, 4),
            "all_get_same_dorm_upper_proxy": round(same, 4),
            "all_get_desired_dorm": round(desired_prob, 4) if desired_dorm is not None else None}
