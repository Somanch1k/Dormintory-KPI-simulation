from __future__ import annotations

from collections import Counter
from .models import Student


class ValidationError(ValueError):
    pass


def validate_students(students: list[Student]) -> None:
    ids = [s.student_id for s in students]
    ranks = [s.rating_position for s in students]
    duplicates = [key for key, count in Counter(ids).items() if count > 1]
    if duplicates:
        raise ValidationError(f"Duplicate student_id values: {duplicates[:5]}")
    if any(rank <= 0 for rank in ranks):
        raise ValidationError("rating_position must be positive")
    if len(set(ranks)) != len(ranks):
        raise ValidationError("Displayed ranking positions must be unique")
    for student in students:
        dorms = [p.dormitory for p in student.priorities]
        if not dorms or len(dorms) != len(set(dorms)):
            raise ValidationError(f"Invalid priorities for {student.student_id}")
