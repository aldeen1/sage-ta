export default function StatBox({ label, value, danger = false }) {
  return (
    <div className="p-2.5 bg-slate-50 rounded-xl border border-slate-100">
      <span className="text-slate-400 block text-[11px] font-medium">{label}</span>
      <span className={`font-bold text-xs mt-0.5 block ${danger ? "text-red-600" : "text-slate-800"}`}>{value}</span>
    </div>
  );
}
