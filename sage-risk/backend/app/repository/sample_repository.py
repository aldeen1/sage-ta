"""Synthetic sample data: 24 made-up students (fake names and numbers, not real data) to try the app without a file."""
from __future__ import annotations

import random

from ..model.upload_rules import SEMESTER_FIELDS, STUDENT_FIELDS
from ..model.workbook import RawSheet, RawWorkbook

PROGRAMS = ["Teknik Informatika", "Sistem Informasi", "Teknik Elektro", "Manajemen"]
FIRST_NAMES = ["Ahmad", "Budi", "Citra", "Dewi", "Eka", "Fajar", "Gita", "Hadi", "Indah", "Joko", "Kirana", "Lukman",
               "Maya", "Nanda", "Okta", "Putri", "Rangga", "Sari", "Tono", "Umar", "Vina", "Wawan", "Yuni", "Zaki"]
LAST_NAMES = ["Pratama", "Santoso", "Wijaya", "Lestari", "Hidayat", "Kusuma", "Nugroho", "Rahayu", "Saputra", "Utami"]
CREDITS_PER_YEAR = 60.0


class SampleRepository:
    def __init__(self, seed: int = 7, count: int = 24):
        self._seed = seed
        self._count = count

    def workbook(self) -> RawWorkbook:
        rnd = random.Random(self._seed)
        student_headers = [f.header for f in STUDENT_FIELDS]
        semester_headers = [f.header for f in SEMESTER_FIELDS]
        students, history = [], []

        for i in range(self._count):
            tier = i % 3  # 0 = high risk, 1 = medium, 2 = low
            if tier == 0:
                year = rnd.randint(3, 5)
                pace, gpa, failed, activity = rnd.uniform(0.25, 0.4), rnd.uniform(1.3, 2.2), rnd.randint(6, 12), rnd.uniform(2, 25)
            elif tier == 1:
                year = rnd.randint(2, 4)
                pace, gpa, failed, activity = rnd.uniform(0.5, 0.65), rnd.uniform(2.1, 2.8), rnd.randint(3, 6), rnd.uniform(15, 60)
            else:
                year = rnd.randint(1, 5)
                pace, gpa, failed, activity = rnd.uniform(0.9, 1.1), rnd.uniform(3.2, 3.9), rnd.randint(0, 1), rnd.uniform(110, 320)

            passed = round(min(year * CREDITS_PER_YEAR * pace, 330) * 2) / 2
            pending = max(0.0, round((240 - passed) * rnd.uniform(0.85, 1.1) * 2) / 2)
            nrp = f"5025{21000 + i * 7 + rnd.randint(0, 5)}"
            name = f"{FIRST_NAMES[i]} {rnd.choice(LAST_NAMES)}"
            values = [nrp, name, rnd.choice(PROGRAMS), year, passed, pending, round(gpa, 2), failed, round(activity, 1)]
            students.append((i + 2, dict(zip(student_headers, values))))

            for semester in range(1, year * 2 + 1):
                credits = max(6, min(24, round(passed / (year * 2) * rnd.uniform(0.8, 1.2))))
                ip = round(min(4.0, max(1.0, gpa + rnd.uniform(-0.3, 0.3))), 2)
                history.append((len(history) + 2, dict(zip(semester_headers, [nrp, semester, credits, ip]))))

        return RawWorkbook(students=RawSheet(student_headers, students), semesters=RawSheet(semester_headers, history))
