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
    portal_students = _parse_saved_portal(source)
    if portal_students:
        return portal_students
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


def _strip_markup(value: str) -> str:
    return " ".join(re.sub(r"<[^>]+>", " ", html.unescape(value)).split())


def _parse_saved_portal(source: str) -> list[Student]:
    """Parse the portal's saved rendered HTML; only accepts complete rating cards."""
    blocks = re.split(r'(?=<div class="rating-card\b)', source)
    students: list[Student] = []
    for block in blocks[1:]:
        rank = re.search(r'tabular-nums[^">]*">\s*(\d+)\s*</span>', block)
        name = re.search(r'font-mono[^">]*">(.*?)</span>', block, re.S)
        gender = re.search(r'title="Стать">\s*([ЖЧ])\s*<', block)
        unit = re.search(r'title="Підрозділ">\s*([^<]+)', block)
        mode = re.search(r'title="Формат навчання">\s*([^<]+)', block)
        status = re.search(r'title="(Подано|Відмова)"', block)
        priorities = re.findall(
            r'title="Пріоритет\s*(\d+)\s*—\s*гурт\s*№(\d+)".*?'
            r'<div[^>]*>\s*№\d+\s*</div>\s*<div[^>]*>\s*([\d.]+)\s*</div>', block, re.S)
        if not all((rank, name, gender, unit, mode, status)) or len(priorities) != 3:
            continue
        parsed = sorted(((int(order), int(dorm), float(score)) for order, dorm, score in priorities))
        if [item[0] for item in parsed] != [1, 2, 3]:
            continue
        full_name = _strip_markup(name.group(1))
        students.append(Student(
            student_id=f"student_{int(rank.group(1)):04d}", rating_position=int(rank.group(1)), name=full_name,
            gender=gender.group(1), unit=unit.group(1).strip(), study_mode=mode.group(1).strip(),
            benefit="Пільга" in full_name, status="submitted" if status.group(1) == "Подано" else "refused",
            priorities=tuple(Priority(dorm, score) for _, dorm, score in parsed),
        ))
    return students
