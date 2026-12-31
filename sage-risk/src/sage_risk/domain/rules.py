"""Aturan kolom templat dan batas nilai. Dipakai oleh validasi unggahan dan oleh penulis templat."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class FieldRule:
    key: str
    header: str
    kind: str  # "text", "int", atau "float"
    minimum: float | None = None
    maximum: float | None = None
    description: str = ""


STUDENT_FIELDS = (
    FieldRule("nrp", "NRP", "text", description="Nomor induk mahasiswa, unik. Hanya dipakai untuk tampilan."),
    FieldRule("nama", "Nama", "text", description="Nama mahasiswa. Hanya dipakai untuk tampilan."),
    FieldRule("program", "Program Studi", "text", description="Program studi. Hanya dipakai untuk tampilan dan penyaringan."),
    FieldRule("tahun_studi", "Tahun", "int", 1, 14, "Tahun studi saat ini, bilangan bulat 1 sampai 14."),
    FieldRule("sks_lulus", "SKS Lulus", "float", 0, 400, "Total kredit yang sudah lulus, 0 sampai 400."),
    FieldRule("sks_tertunda", "SKS Tertunda", "float", 0, 400, "Total kredit yang belum lulus untuk menyelesaikan gelar, 0 sampai 400."),
    FieldRule("ipk", "Rata-rata Nilai", "float", 0, 4, "Indeks prestasi kumulatif skala 0 sampai 4."),
    FieldRule("mk_gagal", "Mata Kuliah Gagal", "int", 0, 60, "Jumlah mata kuliah yang tidak lulus, bilangan bulat 0 sampai 60."),
    FieldRule("aktivitas", "Aktivitas Bulanan", "float", 0, 100000, "Rata-rata jumlah aktivitas pada sistem pembelajaran daring per bulan."),
)

SEMESTER_FIELDS = (
    FieldRule("nrp", "NRP", "text", description="NRP yang sama dengan lembar Mahasiswa."),
    FieldRule("semester", "Semester", "int", 1, 28, "Nomor semester, bilangan bulat 1 sampai 28."),
    FieldRule("sks", "SKS Lulus", "float", 0, 40, "Kredit yang lulus pada semester itu, 0 sampai 40."),
    FieldRule("ip", "IP", "float", 0, 4, "Indeks prestasi semester skala 0 sampai 4."),
)

SHEET_STUDENTS = "Mahasiswa"
SHEET_SEMESTERS = "Riwayat Semester"
SHEET_GUIDE = "Petunjuk"
MAX_ROWS = 5000
