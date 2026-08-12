from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(frozen=True)
class Priority:
    dormitory: int
    score: float | None = None


@dataclass(frozen=True)
class Student:
    student_id: str
    rating_position: int
    name: str | None
    priorities: tuple[Priority, ...]
    status: str = "submitted"
    benefit: bool = False
    gender: str | None = None
    unit: str | None = None
    study_mode: str | None = None
    extra: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class Allocation:
    student_id: str
    dormitory: int | None
    priority: int | None
    reason: str
    slot_type: str | None = None
    slot_position: int | None = None


def student_to_dict(student: Student, anonymize: bool = False) -> dict[str, Any]:
    data = asdict(student)
    data["priorities"] = [asdict(item) for item in student.priorities]
    if anonymize:
        data["name"] = None
    return data


def student_from_dict(data: dict[str, Any]) -> Student:
    return Student(
        student_id=str(data["student_id"]), rating_position=int(data["rating_position"]),
        name=data.get("name"), priorities=tuple(Priority(**p) for p in data.get("priorities", [])),
        status=data.get("status", "submitted"), benefit=bool(data.get("benefit", False)),
        gender=data.get("gender"), unit=data.get("unit"), study_mode=data.get("study_mode"),
        extra=data.get("extra", {}),
    )
