import tempfile
import unittest
from pathlib import Path

from app.allocation import AllocationConfig, allocate
from app.analytics import friend_summary, monte_carlo
from app.models import Priority, Student
from app.storage import write_raw_and_normalized
from app.scraper import parse_first_wave_html
from app.validation import ValidationError, validate_students


def student(sid, rank, priorities, benefit=False):
    return Student(sid, rank, None, tuple(Priority(d) for d in priorities), benefit=benefit)


class SimulatorTests(unittest.TestCase):
    def setUp(self):
        self.students = [student("student_0001", 1, [7, 8]), student("student_0002", 2, [7, 8]), student("student_0003", 3, [8, 7])]

    def test_duplicate_detected(self):
        with self.assertRaises(ValidationError):
            validate_students([self.students[0], self.students[0]])

    def test_one_place_and_capacity(self):
        items = allocate(self.students, AllocationConfig({7: 1, 8: 1}))
        self.assertEqual(sum(x.dormitory is not None for x in items), 2)
        self.assertEqual(len({x.student_id for x in items}), 3)

    def test_quota_not_exceeded(self):
        items = allocate([student("a", 1, [7], True), student("b", 2, [7], True)], AllocationConfig({7: 2}, {7: 1}))
        self.assertEqual(sum(x.dormitory == 7 for x in items), 1)

    def test_gender_specific_capacity_uses_only_gender_places(self):
        students = [
            Student("man", 1, None, (Priority(18),), gender="Ч"),
            Student("woman", 2, None, (Priority(18),), gender="Ж"),
            Student("woman_unisex", 3, None, (Priority(18),), gender="Ж"),
        ]
        items = allocate(students, AllocationConfig({18: 3}, gender_capacities={18: {"Ч": 1, "Ж": 1, "unisex": 1}}))
        self.assertEqual([item.dormitory for item in items], [18, 18, None])

    def test_unisex_is_not_used_when_gender_places_are_exhausted(self):
        students = [
            Student("first", 1, None, (Priority(18),), gender="Ч"),
            Student("second", 2, None, (Priority(18),), gender="Ч"),
        ]
        items = allocate(students, AllocationConfig({18: 1}, gender_capacities={18: {"Ч": 1, "Ж": 0, "unisex": 99}}))
        self.assertEqual(items[0].slot_position, 1)
        self.assertIsNone(items[1].dormitory)

    def test_attempt_position_records_actual_gender_queue(self):
        students = [
            Student("first", 1, None, (Priority(18),), gender="Ч"),
            Student("second", 2, None, (Priority(18),), gender="Ч"),
        ]
        attempts = {}
        allocate(students, AllocationConfig({18: 1}, gender_capacities={18: {"Ч": 1, "Ж": 0, "unisex": 0}}), attempts)
        self.assertEqual(attempts[("first", 18)], 1)
        self.assertEqual(attempts[("second", 18)], 2)

    def test_waitlist(self):
        self.assertEqual(allocate(self.students, AllocationConfig({7: 0, 8: 0}))[0].reason, "waitlist")

    def test_monte_carlo_seed(self):
        self.assertEqual(monte_carlo(self.students, {7: 1, 8: 1}, 20, 7), monte_carlo(self.students, {7: 1, 8: 1}, 20, 7))

    def test_capacity_changes_result(self):
        one = sum(x.dormitory is not None for x in allocate(self.students, AllocationConfig({7: 1, 8: 0})))
        two = sum(x.dormitory is not None for x in allocate(self.students, AllocationConfig({7: 2, 8: 2})))
        self.assertLess(one, two)

    def test_friend_analysis(self):
        mc = monte_carlo(self.students, {7: 1, 8: 1}, 20, 1)
        result = friend_summary(mc, ["student_0001", "student_0002"], 7)
        self.assertIn("all_get_any_dorm", result)

    def test_raw_is_written_once_without_transformation(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); raw = "<html>Хвиля 1</html>"
            write_raw_and_normalized(root, raw, self.students, "https://example.test")
            self.assertEqual((root / "data/raw/first_wave/source.html").read_text(encoding="utf-8"), raw)

    def test_saved_portal_card_is_parsed(self):
        card = '''Хвиля 1<div class="rating-card x"><span class="tabular-nums">1</span><span class="font-mono">Перепелиця Н.М.</span><div title="Стать">Ж</div><div title="Підрозділ">ФІОТ</div><div title="Формат навчання">Очний</div><div title="Пріоритет 1 — гурт №7"><div>№7</div><div>200.00</div></div><div title="Пріоритет 2 — гурт №8"><div>№8</div><div>190.00</div></div><div title="Пріоритет 3 — гурт №11"><div>№11</div><div>180.00</div></div><div title="Подано"></div></div>'''
        result = parse_first_wave_html(card)
        self.assertEqual(result[0].name, "Перепелиця Н.М.")
        self.assertEqual(result[0].priorities[0].dormitory, 7)


if __name__ == "__main__": unittest.main()
