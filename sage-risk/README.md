# SAGE-Risk

Aplikasi satu halaman untuk memprediksi risiko putus studi dari berkas xlsx catatan akademik, menampilkan daftar mahasiswa, dan
menjelaskan skor setiap mahasiswa dengan nilai SHAP. Dibuat untuk Tugas Akhir dengan arsitektur bersih (*clean architecture*).

## Menjalankan

```bash
python -m venv .venv && .venv/Scripts/activate        # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
cp .env.example .env                                   # isi LLM_BASE_URL hanya jika LLM tersedia
python scripts/build_training_data.py <folder berisi student_year_2018/2021/2022.csv>
python scripts/train_model.py                          # menulis model_cache/ dan model_report.json
PYTHONPATH=src uvicorn sage_risk.main:create_default_app --factory --port 8000
```
Buka http://localhost:8000. Tailwind CSS dan font dimuat dari CDN, jadi peramban butuh internet.

## Pengujian
```bash
PYTHONPATH=src pytest --cov=sage_risk        # semua tes
pytest -m "not e2e"                          # tanpa tes peramban (tanpa Edge atau Chrome dan internet)
```
Tes peramban memakai Playwright dengan Edge atau Chrome sistem dan menyimpan tangkapan layar ke `tests/_artifacts/`.

## Lapisan
| Lapisan | Folder | Boleh mengimpor |
|---|---|---|
| Domain | `src/sage_risk/domain` | tidak ada |
| Aplikasi (use case dan port) | `src/sage_risk/application` | domain |
| Adaptor (xlsx, memori, CatBoost, LLM, FastAPI) | `src/sage_risk/adapters` | domain, aplikasi |
| Titik komposisi | `src/sage_risk/main.py` | semua |
Aturan ini diuji oleh `tests/unit/test_architecture.py`.

## Privasi
- Berkas dan hasil hanya ada di memori proses per sesi (cookie `sage_sid`), tanpa basis data. Menghapus data atau menghentikan server menghilangkannya.
- Setiap mahasiswa mendapat UUID. NRP, nama, dan program studi hanya disimpan di brankas identitas dan digabung kembali saat tampilan dibuat.
  Model dan LLM tidak pernah menerimanya. LLM hanya menerima deskripsi fitur, bukan baris mahasiswa.

## Batasan
Model dilatih pada data UPV (Spanyol) dengan proksi kolom (lihat `scripts/build_training_data.py`). Skala nilai, sistem kredit, dan arti
putus studi di universitas lain dapat berbeda, sehingga skor adalah peringatan dan bukan keputusan.
