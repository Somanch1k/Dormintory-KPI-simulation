from __future__ import annotations

import html
import re
from html.parser import HTMLParser
from .models import Priority, Student


class PortalStructureChanged(RuntimeError):
    pass


class _Text(HTMLParser):
    def __init__(self) -> None:
        super().__init__(); self.parts: list[str] = []
    def handle_data(self, data: str) -> None:
        value = " ".join(data.split())
        if value: self.parts.append(value)


def parse_first_wave_html(source: str) -> list[Student]:
    """Fail closed on non-first-wave pages; parser targets a saved rendered HTML snapshot."""
    if not re.search(r"Хвиля\s*1", source, re.I):
        raise PortalStructureChanged("The KPI rating page structure appears to have changed. Automatic parsing was stopped to prevent incorrect simulation.")
    parser = _Text(); parser.feed(source)
    text = "\n".join(parser.parts)
    # Fixture/export format: each row contains rank, name, gender, unit, format, then three №N scores.
    row = re.compile(
        r"(?ms)^\s*(\d+)\s*\n([^\n]+)\s*\n([ЖЧ])\s*\n([^\n]+)\s*\n(Очний|Заочний)\s*\n"
        r"№(\d+)\s*\n([\d.]+)\s*\n№(\d+)\s*\n([\d.]+)\s*\n№(\d+)\s*\n([\d.]+)\s*\n(Подано|Відмова)")
    students: list[Student] = []
    for match in row.finditer(text):
        rank, name, gender, unit, mode, d1, s1, d2, s2, d3, s3, status = match.groups()
        students.append(Student(
            student_id=f"student_{int(rank):04d}", rating_position=int(rank), name=html.unescape(name),
            gender=gender, unit=unit, study_mode=mode, benefit="Пільга" in name,
            status="submitted" if status == "Подано" else "refused",
            priorities=(Priority(int(d1), float(s1)), Priority(int(d2), float(s2)), Priority(int(d3), float(s3))),
        ))
    if not students:
        raise PortalStructureChanged("The KPI rating page structure appears to have changed. Automatic parsing was stopped to prevent incorrect simulation.")
    return students
