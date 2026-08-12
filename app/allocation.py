from __future__ import annotations

from dataclasses import dataclass
from .models import Allocation, Student


@dataclass(frozen=True)
class AllocationConfig:
    capacities: dict[int, int]
    benefit_quota: dict[int, int] | None = None


def allocate(students: list[Student], config: AllocationConfig) -> list[Allocation]:
    """Model assumption: published rank then priorities determine allocation."""
    remaining = dict(config.capacities)
    used_quota = {dorm: 0 for dorm in remaining}
    output: list[Allocation] = []
    for student in sorted(students, key=lambda s: s.rating_position):
        assigned = None
        assigned_priority = None
        for index, priority in enumerate(student.priorities, start=1):
            dorm = priority.dormitory
            if remaining.get(dorm, 0) <= 0:
                continue
            quota = (config.benefit_quota or {}).get(dorm)
            if student.benefit and quota is not None and used_quota[dorm] >= quota:
                continue
            assigned, assigned_priority = dorm, index
            remaining[dorm] -= 1
            if student.benefit and quota is not None:
                used_quota[dorm] += 1
            break
        output.append(Allocation(student.student_id, assigned, assigned_priority,
                                 "allocated" if assigned else "waitlist"))
    return output
