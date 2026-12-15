// Four count tiles. Clicking a risk tile filters the table by that level.
export default function SummaryTiles({ summary, onSelectRisk }) {
  return (
    <div id="tilesContainer" className="grid grid-cols-2 lg:grid-cols-4 gap-4">
      <Tile label="Total Mahasiswa" value={summary.total} color="text-slate-800" />
      <Tile label="Risiko Tinggi" value={summary.high} color="text-red-600" onClick={() => onSelectRisk("High")} />
      <Tile label="Risiko Sedang" value={summary.medium} color="text-amber-600" onClick={() => onSelectRisk("Medium")} />
      <Tile label="Risiko Rendah" value={summary.low} color="text-emerald-600" onClick={() => onSelectRisk("Low")} />
    </div>
  );
}

function Tile({ label, value, color, onClick }) {
  const clickable = onClick ? "cursor-pointer hover:border-slate-300 transition" : "";
  return (
    <div onClick={onClick} className={`bg-white p-5 rounded-2xl border border-slate-200/90 shadow-sm flex flex-col justify-center ${clickable}`}>
      <span className="text-xs font-bold uppercase tracking-wider text-slate-500">{label}</span>
      <div className={`text-3xl font-extrabold mt-2 tabular ${color}`}>{value}</div>
    </div>
  );
}
