// Small line chart of one value per semester (S1, S2, ...). Values are capped at maxValue.

const WIDTH = 320;
const HEIGHT = 95;
const PAD = { left: 32, right: 16, top: 16, bottom: 22 };
const PLOT_WIDTH = WIDTH - PAD.left - PAD.right;
const PLOT_HEIGHT = HEIGHT - PAD.top - PAD.bottom;

export default function LineChart({ values, maxValue, color }) {
  if (values.length === 0) {
    return <p className="text-xs text-slate-400 py-6 text-center">Riwayat semester tidak tersedia pada berkas.</p>;
  }

  const lastIndex = Math.max(1, values.length - 1);
  const points = values.map((value, i) => ({
    x: PAD.left + (i / lastIndex) * PLOT_WIDTH,
    y: PAD.top + (1 - Math.min(value, maxValue) / maxValue) * PLOT_HEIGHT,
  }));
  const gridLines = [0, 0.5, 1].map((share) => ({
    y: PAD.top + share * PLOT_HEIGHT,
    label: (maxValue * (1 - share)).toFixed(maxValue <= 4 ? 2 : 0),
  }));

  return (
    <svg viewBox={`0 0 ${WIDTH} ${HEIGHT}`} className="w-full h-24 overflow-visible">
      {gridLines.map((line) => (
        <g key={line.y}>
          <line x1={PAD.left} y1={line.y} x2={WIDTH - PAD.right} y2={line.y} stroke="#f1f5f9" />
          <text x={PAD.left - 6} y={line.y + 3} fontSize="8" fill="#94a3b8" textAnchor="end">
            {line.label}
          </text>
        </g>
      ))}
      <polyline
        fill="none"
        stroke={color}
        strokeWidth="2.2"
        strokeLinecap="round"
        strokeLinejoin="round"
        points={points.map((p) => `${p.x.toFixed(1)},${p.y.toFixed(1)}`).join(" ")}
      />
      {points.map((p, i) => (
        <g key={i}>
          <circle cx={p.x} cy={p.y} r="3.5" fill="#fff" stroke={color} strokeWidth="2" />
          <text x={p.x} y={HEIGHT - 7} fontSize="8" fontWeight="600" fill="#64748b" textAnchor="middle">
            S{i + 1}
          </text>
        </g>
      ))}
    </svg>
  );
}
