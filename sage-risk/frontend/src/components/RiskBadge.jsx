import { RISK_STYLES } from "../constants/display.js";

export default function RiskBadge({ level }) {
  const style = RISK_STYLES[level];
  return (
    <span className={`inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold bg-white border border-slate-200 ${style.text}`}>
      <span className={`w-1.5 h-1.5 rounded-full shrink-0 ${style.dot}`}></span>
      {style.label}
    </span>
  );
}
