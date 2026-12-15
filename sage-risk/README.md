# SAGE-Risk

Aplikasi satu halaman untuk memprediksi risiko putus studi dari berkas xlsx catatan akademik, menampilkan daftar mahasiswa, dan
menjelaskan skor setiap mahasiswa dengan nilai SHAP. Dibuat untuk Tugas Akhir.

- `backend/`: Python, FastAPI. Struktur folder mengikuti [fastapi-clean-architecture](https://github.com/jujumilk3/fastapi-clean-architecture).
- `frontend/`: React (Vite) dengan Tailwind CSS.

## Menjalankan (satu server)

Pertama kali saja:
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r backend\requirements.txt
Copy-Item backend\.env.example backend\.env      # isi LLM_BASE_URL hanya jika LLM tersedia
cd frontend; npm install; cd ..
```
Jika `backend\model_cache\` belum ada, latih model dahulu (dari folder `backend`):
```powershell
python scripts\build_training_data.py <folder berisi student_year_2018/2021/2022.csv>
python scripts\train_model.py                    # menulis model_cache\ dan model_report.json
```
Menjalankan aplikasi (dari folder `frontend`). Perintah ini membangun React lalu menyalakan backend:
```powershell
npm run start
```
Atau tanpa membangun ulang, dari folder `backend`:
```powershell
..\.venv\Scripts\python.exe -m uvicorn app.main:create_app --factory --port 8000
```
Buka http://localhost:8000. Backend menyajikan hasil `npm run build` dari `frontend\dist`. Dokumentasi API ada di http://localhost:8000/docs.

## Mode pengembangan frontend

Jalankan backend seperti di atas, lalu di terminal kedua `cd frontend; npm run dev` dan buka http://localhost:5173.
Perubahan pada kode React langsung terlihat. Vite meneruskan setiap panggilan `/api` ke port 8000.

## Pengujian (dari folder `backend`)
```powershell
..\.venv\Scripts\python.exe -m pytest                  # semua tes, tes peramban butuh frontend\dist dan Edge atau Chrome
..\.venv\Scripts\python.exe -m pytest -m "not e2e"     # tanpa tes peramban
```
Tes peramban (Playwright) menyimpan tangkapan layar ke `backend\tests\_artifacts\`.

## Struktur

```
backend/app/
  main.py                 membuat aplikasi FastAPI
  api/endpoints/          Controller: menerima HTTP dan memanggil service (health, template, cohort, prediction, student)
  core/                   config, exceptions (galat dan format JSON-nya), container (menyusun semua objek), dependencies
  services/               Business Logic: satu service per kelompok use case (template, cohort, prediction, student, validasi)
  repository/             Repository: penyimpanan sesi di memori, baca dan tulis xlsx, data sampel
  ml/                     model CatBoost, pelatihan, penyaran fitur oleh LLM
  model/                  entitas: mahasiswa, risiko, fitur turunan, aturan kolom templat
  schema/                 bentuk JSON respons API (Pydantic)
frontend/src/
  App.jsx                 tiga tampilan: unggah, daftar, detail
  api/client.js           semua panggilan ke backend
  pages/                  UploadPage, StudentListPage, StudentDetailPage
  components/             tabel, filter, ubin ringkasan, gauge, grafik garis, panel SHAP
  constants/display.js    label dan warna
```
Arah ketergantungan `api -> services -> repository / ml -> model` diuji oleh `backend/tests/unit/test_architecture.py`.

## Privasi
- Berkas dan hasil hanya ada di memori proses per sesi (cookie `sage_sid`), tanpa basis data. Menghapus data atau menghentikan server menghilangkannya.
- Setiap mahasiswa mendapat UUID. NRP, nama, dan program studi disimpan terpisah dan digabung kembali hanya saat daftar dibuat.
  Model dan LLM tidak pernah menerimanya. LLM hanya menerima deskripsi fitur, bukan baris mahasiswa.

## Batasan
Model dilatih pada data UPV (Spanyol) dengan proksi kolom (lihat `backend/scripts/build_training_data.py`). Skala nilai, sistem kredit, dan arti
putus studi di universitas lain dapat berbeda, sehingga skor adalah peringatan dan bukan keputusan.
