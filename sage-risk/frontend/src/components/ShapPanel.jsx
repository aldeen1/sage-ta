import { FEATURES } from "../constants/display.js";

// SHAP values split in two groups: features that push the risk up and features that pull it down.
export default function ShapPanel({ contributions }) {
  const largest = Math.max(...contributions.map((c) => Math.abs(c.value)), 1e-9);
  const raising = contributions.filter((c) => c.value >= 0).sort((a, b) => b.value - a.value);
  const lowering = contributions.filter((c) => c.value < 0).sort((a, b) => a.value - b.value);

  return (
    <div className="space-y-5">
      <div className="space-y-2.5">
        <GroupHeader title="Faktor Peningkat Risiko (Kritis)" note="Mendorong DO" color="text-rose-700" dot="bg-rose-500" />
        <FactorList items={raising} raising largest={largest} />
      </div>
      <div className="space-y-2.5 pt-2 border-t border-slate-100">
        <GroupHeader title="Faktor Protektif (Penurun Risiko)" note="Mendukung Ketahanan" color="text-emerald-700" dot="bg-emerald-500" />
        <FactorList items={lowering} raising={false} largest={largest} />
      </div>
    </div>
  );
}

function GroupHeader({ title, note, color, dot }) {
  return (
    <div className="flex items-center justify-between">
      <div className={`inline-flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider ${color}`}>
        <span className={`w-2 h-2 rounded-full ${dot}`}></span>
        {title}
      </div>
      <span className="text-[11px] text-slate-400 font-medium">{note}</span>
    </div>
  );
}

function FactorList({ items, raising, largest }) {
  if (items.length === 0) {
    return <p className="text-xs text-slate-400 italic py-2">Tidak ada faktor dominan di kategori ini.</p>;
  }
  return (
    <div className="space-y-2">
      {items.map((item) => (
        <Factor key={item.feature} item={item} raising={raising} largest={largest} />
      ))}
    </div>
  );
}

function Factor({ item, raising, largest }) {
  const feature = FEATURES[item.feature] || { label: item.feature, description: "" };
  const barWidth = Math.min(100, Math.max(6, (Math.abs(item.value) / largest) * 100));
  const valueStyle = raising ? "text-red-600 border-red-200/80" : "text-emerald-700 border-emerald-200/80";

  return (
    <div className={`p-3 rounded-xl bg-slate-50/80 border border-slate-100 transition space-y-2 ${raising ? "hover:border-red-200" : "hover:border-emerald-200"}`}>
      <div className="flex items-center justify-between gap-2">
        <div>
          <div className="font-bold text-xs text-slate-800">{feature.label}</div>
          <div className="text-[11px] text-slate-500">{feature.description}</div>
        </div>
        <span className={`font-mono text-xs font-bold px-2 py-0.5 rounded bg-white border shrink-0 tabular ${valueStyle}`}>
          {raising ? "+" : ""}
          {item.value.toFixed(3)}
        </span>
      </div>
      <div className="h-2 w-full bg-slate-200/70 rounded-full overflow-hidden">
        <div className={`h-full rounded-full ${raising ? "bg-rose-400" : "bg-emerald-500"}`} style={{ width: `${barWidth.toFixed(1)}%` }}></div>
      </div>
    </div>
  );
}
