import { SearchIcon } from "./Icons.jsx";

const SELECT_CLASS = "bg-white text-xs sm:text-sm border border-slate-200 rounded-xl px-3 py-2 text-slate-700";

// Search box, risk and programme filters, the re-upload button and the row count.
export default function StudentFilters({ programs, searchText, onSearchTextChange, risk, program, onFilterChange, shown, total, onReset }) {
  return (
    <div className="p-4 sm:p-5 border-b border-slate-200 bg-slate-50/60 flex flex-col md:flex-row gap-3 items-stretch md:items-center justify-between">
      <div className="flex-1 flex flex-col sm:flex-row gap-2.5">
        <div className="relative flex-1 min-w-[220px]">
          <SearchIcon className="w-4 h-4 text-slate-400 absolute left-3.5 top-3" />
          <input
            id="q"
            type="text"
            placeholder="Cari NRP atau nama mahasiswa..."
            value={searchText}
            onChange={(event) => onSearchTextChange(event.target.value)}
            className="w-full pl-9 pr-4 py-2 bg-white text-xs sm:text-sm border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-[#3D73FF]/20 focus:border-[#3D73FF] transition"
          />
        </div>

        <select id="fRisk" value={risk} onChange={(event) => onFilterChange({ risk: event.target.value })} className={SELECT_CLASS}>
          <option value="">Semua Tingkat Risiko</option>
          <option value="High">Risiko Tinggi (60% atau lebih)</option>
          <option value="Medium">Risiko Sedang (30% sampai 60%)</option>
          <option value="Low">Risiko Rendah (di bawah 30%)</option>
        </select>

        <select id="fProg" value={program} onChange={(event) => onFilterChange({ program: event.target.value })} className={SELECT_CLASS}>
          <option value="">Semua Program Studi</option>
          {programs.map((name) => (
            <option key={name} value={name}>
              {name}
            </option>
          ))}
        </select>
      </div>

      <div className="flex items-center gap-2 self-end md:self-auto">
        <button
          id="btnReset"
          onClick={onReset}
          className="text-xs font-semibold px-3 py-1.5 rounded-lg text-slate-600 hover:text-slate-900 bg-white hover:bg-slate-100 transition border border-slate-200 mr-1"
        >
          Unggah Ulang
        </button>
        <span id="rowCountPill" className="text-xs font-bold px-3 py-1.5 rounded-lg bg-blue-50 text-[#3D73FF] border border-blue-100">
          {shown} dari {total} Mahasiswa
        </span>
      </div>
    </div>
  );
}
