"""Membuat data/upv_train.csv dari berkas UPV per tahun (student_year_2018, 2021, 2022).

Pemetaan kolom UPV ke kolom templat aplikasi (semuanya hanya angka, tanpa identitas):
  tahun_studi  = tahun berkas - anyo_ingreso + 1
  sks_lulus    = cred_sup_tit
  sks_tertunda = cred_pend_sup_tit
  ipk          = nota_asig_hash / 2.5   (skala UPV 0 sampai 10 diubah ke skala 0 sampai 4)
  mk_gagal     = pembulatan (cred_mat_total - cred_sup_total) / 6   (kredit diambil yang tidak lulus, 6 kredit per mata kuliah)
  aktivitas    = rata-rata kolom pft_events_* (aktivitas sistem pembelajaran daring per bulan)
  dropout      = 1 jika abandono_hash == "A"

Pemakaian: python scripts/build_training_data.py <folder student_year_*.csv>
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

OUT = Path(__file__).resolve().parents[1] / "data" / "upv_train.csv"


def build(upv_dir: Path) -> pd.DataFrame:
    frames = []
    for year in (2018, 2021, 2022):
        df = pd.read_csv(upv_dir / f"student_year_{year}.csv")
        events = [c for c in df.columns if re.match(r"^pft_events_", c)]
        out = pd.DataFrame({
            "year": year,
            "tahun_studi": (year - df["anyo_ingreso"] + 1).clip(1, 14),
            "sks_lulus": df["cred_sup_tit"],
            "sks_tertunda": df["cred_pend_sup_tit"],
            "ipk": df["nota_asig_hash"] / 2.5,
            "mk_gagal": ((df["cred_mat_total"] - df["cred_sup_total"]).clip(lower=0) / 6).round(),
            "aktivitas": df[events].mean(axis=1),
            "dropout": (df["abandono_hash"] == "A").astype(int),
        })
        frames.append(out)
    return pd.concat(frames, ignore_index=True)


if __name__ == "__main__":
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[4] / "penelitian" / "experiments" / "_data" / "processed" / "upv"
    data = build(src)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    data.to_csv(OUT, index=False)
    print(f"{len(data)} baris ditulis ke {OUT}")
    print(data.describe().T[["count", "mean", "min", "max"]].round(3))
    print("tingkat dropout:", round(float(data["dropout"].mean()), 4))
