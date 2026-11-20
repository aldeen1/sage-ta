"""Data contoh sintetis 24 mahasiswa (nama dan angka tiruan, bukan data nyata) untuk demonstrasi tanpa berkas."""
from __future__ import annotations

import random

from ...application.ports import RawSheet, RawWorkbook, SampleDataProvider
from ...domain.rules import SEMESTER_FIELDS, STUDENT_FIELDS

PROGRAMS = ["Teknik Informatika", "Sistem Informasi", "Teknik Elektro", "Manajemen"]
FIRST = ["Ahmad", "Budi", "Citra", "Dewi", "Eka", "Fajar", "Gita", "Hadi", "Indah", "Joko", "Kirana", "Lukman",
         "Maya", "Nanda", "Okta", "Putri", "Rangga", "Sari", "Tono", "Umar", "Vina", "Wawan", "Yuni", "Zaki"]
LAST = ["Pratama", "Santoso", "Wijaya", "Lestari", "Hidayat", "Kusuma", "Nugroho", "Rahayu", "Saputra", "Utami"]


class SyntheticSampleProvider(SampleDataProvider):
    def __init__(self, seed: int = 7, count: int = 24):
        self._seed, self._count = seed, count

    def workbook(self) -> RawWorkbook:
        rnd = random.Random(self._seed)
        s_headers = [f.header for f in STUDENT_FIELDS]
        h_headers = [f.header for f in SEMESTER_FIELDS]
        students, history = [], []
        for i in range(self._count):
            tier = i % 3  # 0 berisiko tinggi, 1 sedang, 2 rendah
            tahun = rnd.randint(3, 5) if tier == 0 else rnd.randint(2, 4) if tier == 1 else rnd.randint(1, 5)
            if tier == 0:
                pace, ipk, gagal, akt = rnd.uniform(0.25, 0.4), rnd.uniform(1.3, 2.2), rnd.randint(6, 12), rnd.uniform(2, 25)
            elif tier == 1:
                pace, ipk, gagal, akt = rnd.uniform(0.5, 0.65), rnd.uniform(2.1, 2.8), rnd.randint(3, 6), rnd.uniform(15, 60)
            else:
                pace, ipk, gagal, akt = rnd.uniform(0.9, 1.1), rnd.uniform(3.2, 3.9), rnd.randint(0, 1), rnd.uniform(110, 320)
            per_year = 60.0
            lulus = round(min(tahun * per_year * pace, 330) * 2) / 2
            pending = max(0.0, round((240 - lulus) * rnd.uniform(0.85, 1.1) * 2) / 2)
            nrp = f"5025{21000 + i * 7 + rnd.randint(0, 5)}"
            students.append((i + 2, dict(zip(s_headers, [
                nrp, f"{FIRST[i]} {rnd.choice(LAST)}", rnd.choice(PROGRAMS), tahun, lulus, pending, round(ipk, 2), gagal, round(akt, 1)]))))
            for sem in range(1, tahun * 2 + 1):
                history.append((len(history) + 2, dict(zip(h_headers, [
                    nrp, sem, max(6, min(24, round(lulus / (tahun * 2) * rnd.uniform(0.8, 1.2)))), round(min(4.0, max(1.0, ipk + rnd.uniform(-0.3, 0.3))), 2)]))))
        return RawWorkbook(students=RawSheet(s_headers, students), semesters=RawSheet(h_headers, history))
