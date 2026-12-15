import { useRef, useState } from "react";

import { TEMPLATE_URL, loadSampleData, runPrediction, uploadFile } from "../api/client.js";
import { DownloadIcon, PlayIcon, UploadCloudIcon } from "../components/Icons.jsx";
import UploadError from "../components/UploadError.jsx";

const COLUMN_HINTS = ["Kolom NRP", "Nama Mahasiswa", "SKS Lulus", "SKS Tertunda", "IPK Kumulatif"];

export default function UploadPage({ onDataLoaded }) {
  const fileInput = useRef(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);

  // load the data (file or sample), run the prediction, then show the list
  async function loadAndPredict(loadData) {
    setError(null);
    setBusy(true);
    try {
      const upload = await loadData();
      await runPrediction();
      onDataLoaded(upload);
    } catch (err) {
      setError(err.error || { message: "Server tidak dapat dihubungi" });
      setBusy(false);
    }
  }

  function handleFile(file) {
    if (!file) return;
    if (!/\.xlsx$/i.test(file.name)) {
      setError({ message: `Berkas harus berekstensi .xlsx: ${file.name}` });
      return;
    }
    loadAndPredict(() => uploadFile(file));
  }

  function handleDrop(event) {
    event.preventDefault();
    handleFile(event.dataTransfer.files[0]);
  }

  function handleKeyDown(event) {
    if (event.key === "Enter" || event.key === " ") fileInput.current.click();
  }

  return (
    <section id="vUpload">
      <div className="max-w-3xl mx-auto space-y-6 pt-4">
        <div className="bg-white rounded-2xl border border-slate-200/90 shadow-sm p-6 sm:p-8 space-y-6">
          <div className="border-b border-slate-100 pb-4">
            <h2 className="text-lg font-bold text-slate-900">1. Masukkan Berkas Data Akademik Mahasiswa</h2>
            <p className="text-xs text-slate-500 mt-1">Format yang didukung: berkas .xlsx sesuai templat SAGE-Risk</p>
          </div>

          <input
            ref={fileInput}
            id="fileInput"
            type="file"
            accept=".xlsx"
            className="hidden"
            onChange={(event) => {
              handleFile(event.target.files[0]);
              event.target.value = "";
            }}
          />

          <div
            id="dropZone"
            role="button"
            tabIndex={0}
            aria-label="Pilih berkas xlsx"
            onClick={() => fileInput.current.click()}
            onKeyDown={handleKeyDown}
            onDragOver={(event) => event.preventDefault()}
            onDrop={handleDrop}
            className="border-2 border-dashed border-slate-200 hover:border-[#3D73FF] bg-slate-50/60 hover:bg-blue-50/40 rounded-2xl p-8 sm:p-12 text-center transition cursor-pointer group"
          >
            <div className="w-16 h-16 mx-auto rounded-2xl bg-blue-50 text-[#3D73FF] flex items-center justify-center group-hover:scale-105 group-hover:bg-[#3D73FF] group-hover:text-white transition-all shadow-sm mb-4">
              <UploadCloudIcon className="w-8 h-8" />
            </div>
            <h3 className="text-base font-bold text-slate-800">
              Tarik dan lepaskan berkas .xlsx ke sini, atau klik untuk memilih berkas
            </h3>
            <p className="text-xs text-slate-500 mt-2 max-w-md mx-auto">
              Tanpa berkas, gunakan tombol data sampel di bawah untuk mencoba aplikasi.
            </p>
            <div className="mt-5 flex flex-wrap justify-center gap-2">
              {COLUMN_HINTS.map((hint) => (
                <span key={hint} className="text-[11px] font-medium px-2.5 py-1 rounded-md bg-white border border-slate-200 text-slate-600">
                  {hint}
                </span>
              ))}
            </div>
          </div>

          {error && <UploadError error={error} />}
          {busy && <div className="text-sm text-slate-500 text-center">Memproses data dan menghitung prediksi...</div>}

          <div className="flex flex-col sm:flex-row gap-3 pt-2">
            <button
              id="btnSample"
              disabled={busy}
              onClick={() => loadAndPredict(loadSampleData)}
              className="flex-1 inline-flex items-center justify-center gap-2.5 px-6 py-3.5 rounded-xl bg-[#3D73FF] hover:bg-[#2b62f0] active:scale-[0.99] text-white font-bold text-sm shadow-md shadow-blue-200 transition disabled:opacity-60"
            >
              <PlayIcon className="w-4 h-4" />
              Gunakan Data Sampel (24 Mahasiswa Sintetis)
            </button>
            <a
              id="btnTemplate"
              href={TEMPLATE_URL}
              download
              className="inline-flex items-center justify-center gap-2 px-5 py-3.5 rounded-xl bg-white hover:bg-slate-50 text-slate-700 border border-slate-200 text-sm font-semibold transition shadow-sm"
            >
              <DownloadIcon className="w-4 h-4 text-slate-500" />
              Unduh Templat .XLSX
            </a>
          </div>
        </div>
      </div>
    </section>
  );
}
