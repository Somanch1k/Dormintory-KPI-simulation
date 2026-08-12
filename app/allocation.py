from __future__ import annotations

from dataclasses import dataclass
from .models import Allocation, Student


@dataclass(frozen=True)
class AllocationConfig:
    capacities: dict[int, int]
    benefit_quota: dict[int, int] | None = None
    gender_capacities: dict[int, dict[str, int]] | None = None


def allocate(
    students: list[Student], config: AllocationConfig,
    attempt_positions: dict[tuple[str, int], int] | None = None,
) -> list[Allocation]:
    """Model assumption: published rank then priorities determine allocation."""
    remaining = dict(config.capacities)
    gender_remaining = {dorm: dict(values) for dorm, values in (config.gender_capacities or {}).items()}
    gender_used = {dorm: {gender: 0 for gender in values} for dorm, values in gender_remaining.items()}
    attempts = {dorm: {gender: 0 for gender in values} for dorm, values in gender_remaining.items()}
    used_quota = {dorm: 0 for dorm in remaining}
    output: list[Allocation] = []
    for student in sorted(students, key=lambda s: s.rating_position):
        assigned = None
        assigned_priority = None
        assigned_slot_type = None
        assigned_slot_position = None
        for index, priority in enumerate(student.priorities, start=1):
            dorm = priority.dormitory
            gender_slots = gender_remaining.get(dorm)
            if gender_slots is not None and student.gender in attempts[dorm]:
                attempts[dorm][student.gender] += 1
                if attempt_positions is not None:
                    attempt_positions[(student.student_id, dorm)] = attempts[dorm][student.gender]
            if remaining.get(dorm, 0) <= 0:
                continue
            if gender_slots is not None and gender_slots.get(student.gender or "", 0) <= 0:
                continue
            quota = (config.benefit_quota or {}).get(dorm)
            if student.benefit and quota is not None and used_quota[dorm] >= quota:
                continue
            assigned, assigned_priority = dorm, index
            remaining[dorm] -= 1
            if gender_slots is not None:
                slot = student.gender
                gender_slots[slot] -= 1
                assigned_slot_type = slot
                gender_used[dorm][slot] += 1
                assigned_slot_position = gender_used[dorm][slot]
            if student.benefit and quota is not None:
                used_quota[dorm] += 1
            break
        output.append(Allocation(student.student_id, assigned, assigned_priority,
                                 "allocated" if assigned else "waitlist", assigned_slot_type, assigned_slot_position))
    return output
