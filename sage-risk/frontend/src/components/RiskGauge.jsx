import { RISK_STYLES, percent } from "../constants/display.js";
import RiskBadge from "./RiskBadge.jsx";

const CENTER_X = 100;
const CENTER_Y = 90;
const RADIUS = 75;

// Half-circle gauge: the coloured arc grows from left (0%) to right (100%).
export default function RiskGauge({ probability, level }) {
  const angle = Math.PI * (1 - probability);
  const endX = CENTER_X + RADIUS * Math.cos(angle);
  const endY = CENTER_Y - RADIUS * Math.sin(angle);
  const start = `M ${CENTER_X - RADIUS} ${CENTER_Y}`;

  return (
    <div className="flex flex-col items-center justify-center p-2">
      <svg viewBox="0 0 200 115" className="w-44 sm:w-48">
        <path d={`${start} A ${RADIUS} ${RADIUS} 0 0 1 ${CENTER_X + RADIUS} ${CENTER_Y}`} fill="none" stroke="#f1f5f9" strokeWidth="14" strokeLinecap="round" />
        <path
          d={`${start} A ${RADIUS} ${RADIUS} 0 0 1 ${endX.toFixed(1)} ${endY.toFixed(1)}`}
          fill="none"
          stroke={RISK_STYLES[level].hex}
          strokeWidth="14"
          strokeLinecap="round"
        />
        <text x="100" y="85" textAnchor="middle" fontSize="28" fontWeight="800" fill="#0f172a">
          {percent(probability)}%
        </text>
        <text x="100" y="104" textAnchor="middle" fontSize="11" fontWeight="600" fill="#64748b">
          Probabilitas DO
        </text>
      </svg>
      <div className="mt-1">
        <RiskBadge level={level} />
      </div>
    </div>
  );
}
