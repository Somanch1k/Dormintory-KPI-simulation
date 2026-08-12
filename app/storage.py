from __future__ import annotations

import csv, hashlib, json
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path
from .models import Priority, Student, student_from_dict, student_to_dict


def write_raw_and_normalized(root: Path, source_html: str, students: list[Student], source_url: str) -> dict:
    raw = root / "data" / "raw" / "first_wave"; normalized = root / "data" / "normalized"
    raw.mkdir(parents=True, exist_ok=True); normalized.mkdir(parents=True, exist_ok=True)
    (raw / "source.html").write_text(source_html, encoding="utf-8")
    source_json = [student_to_dict(s) for s in students]
    (raw / "source.json").write_text(json.dumps(source_json, ensure_ascii=False, indent=2), encoding="utf-8")
    fields = sorted({key for row in source_json for key in row})
    metadata = {"source_url": source_url, "wave": "first", "downloaded_at": datetime.now(timezone.utc).isoformat(),
                "records_count": len(students), "fields": fields,
                "source_hash": hashlib.sha256(source_html.encode()).hexdigest()}
    (raw / "metadata.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")
    safe = [student_to_dict(s, anonymize=True) for s in students]
    (normalized / "students.json").write_text(json.dumps(safe, ensure_ascii=False, indent=2), encoding="utf-8")
    with (normalized / "students.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=["student_id", "rating_position", "gender", "unit", "study_mode", "benefit", "status", "priorities"])
        writer.writeheader()
        for row in safe:
            writer.writerow({key: row.get(key) for key in writer.fieldnames if key != "priorities"}
                            | {"priorities": json.dumps(row["priorities"], ensure_ascii=False)})
    return metadata


def load_normalized(root: Path) -> list[Student]:
    path = root / "data" / "normalized" / "students.json"
    return [student_from_dict(row) for row in json.loads(path.read_text(encoding="utf-8"))]


def load_local_students(root: Path) -> list[Student]:
    """Use names only from the local, Git-ignored raw dataset."""
    raw_path = root / "data" / "raw" / "first_wave" / "source.json"
    students = ([student_from_dict(row) for row in json.loads(raw_path.read_text(encoding="utf-8"))]
                if raw_path.is_file() else load_normalized(root))
    override_path = root / "data" / "local_overrides.json"
    if not override_path.is_file():
        return students
    orders = json.loads(override_path.read_text(encoding="utf-8")).get("priority_order", {})
    updated = []
    for student in students:
        order = orders.get(student.student_id)
        if order is None:
            updated.append(student); continue
        priority_by_dorm = {item.dormitory: item for item in student.priorities}
        if len(order) != len(student.priorities) or len(order) != len(set(order)):
            raise ValueError(f"Invalid priority override for {student.student_id}")
        updated.append(replace(student, priorities=tuple(
            priority_by_dorm.get(dorm, Priority(dormitory=dorm)) for dorm in order
        )))
    return updated
