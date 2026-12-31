// Labels and colours used across the pages.

export const FEATURES = {
  sks_tertunda: { label: "SKS Tertunda", description: "Beban mata kuliah mengulang atau tertunda" },
  mk_gagal: { label: "Mata Kuliah Gagal", description: "Jumlah mata kuliah tidak lulus" },
  ipk: { label: "IPK Kumulatif", description: "Pencapaian indeks prestasi kumulatif" },
  sks_lulus: { label: "SKS Lulus Kumulatif", description: "Capaian total kredit kelulusan" },
  aktivitas: { label: "Keaktifan Akademik Bulanan", description: "Frekuensi interaksi pada sistem pembelajaran daring" },
  tahun_studi: { label: "Tahun Studi", description: "Lama studi yang sudah ditempuh" },
  rasio_kemajuan_kredit: { label: "Rasio Kemajuan Kredit", description: "Fitur turunan: SKS lulus dibanding total SKS" },
};

export const RISK_STYLES = {
  High: { label: "Risiko Tinggi", text: "text-red-600", dot: "bg-red-600", bar: "bg-red-500", hex: "#dc2626" },
  Medium: { label: "Risiko Sedang", text: "text-amber-600", dot: "bg-amber-500", bar: "bg-amber-500", hex: "#d97706" },
  Low: { label: "Risiko Rendah", text: "text-emerald-600", dot: "bg-emerald-500", bar: "bg-emerald-500", hex: "#16a34a" },
};

export const TABLE_COLUMNS = [
  { key: "nrp", label: "NRP Mahasiswa", align: "text-left" },
  { key: "name", label: "Nama Lengkap", align: "text-left" },
  { key: "program", label: "Program Studi", align: "text-left" },
  { key: "tahun_studi", label: "Tahun Studi", align: "text-center" },
  { key: "sks_lulus", label: "SKS Lulus", align: "text-right" },
  { key: "sks_tertunda", label: "SKS Tertunda", align: "text-right" },
  { key: "ipk", label: "IPK Kumulatif", align: "text-right" },
  { key: "probability", label: "Probabilitas Dropout", align: "text-left" },
  { key: "level", label: "Status Risiko", align: "text-center" },
];

export const EMPTY_FILTERS = { q: "", risk: "", program: "", sort: "probability", dir: "desc" };

export const MANY_PENDING_CREDITS = 60;
export const MANY_FAILED_COURSES = 2;

export function percent(probability) {
  return (probability * 100).toFixed(1);
}
