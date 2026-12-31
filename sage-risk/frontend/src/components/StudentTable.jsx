import { MANY_PENDING_CREDITS, RISK_STYLES, TABLE_COLUMNS, percent } from "../constants/display.js";
import RiskBadge from "./RiskBadge.jsx";

// The student table. Clicking a header sorts by it, clicking a row opens the detail page.
export default function StudentTable({ students, sort, dir, onSort, onOpenStudent }) {
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-left border-collapse text-xs sm:text-sm">
        <thead>
          <tr id="thead" className="bg-slate-100/80 border-b border-slate-200 text-slate-600 uppercase tracking-wider text-[11px] font-bold">
            {TABLE_COLUMNS.map((column) => (
              <th
                key={column.key}
                data-k={column.key}
                onClick={() => onSort(column.key)}
                className={`px-3.5 py-3 cursor-pointer select-none hover:bg-slate-200/60 transition whitespace-nowrap ${column.align}`}
              >
                {column.label}
                {sort === column.key && <span className="text-[#3D73FF] font-black"> {dir === "desc" ? "▼" : "▲"}</span>}
              </th>
            ))}
          </tr>
        </thead>
        <tbody id="tbody" className="divide-y divide-slate-100">
          {students.length === 0 ? (
            <tr>
              <td colSpan={TABLE_COLUMNS.length} className="px-6 py-12 text-center text-slate-400">
                Tidak ada mahasiswa yang cocok dengan kriteria filter pencarian.
              </td>
            </tr>
          ) : (
            students.map((student) => <StudentRow key={student.uuid} student={student} onOpen={() => onOpenStudent(student.uuid)} />)
          )}
        </tbody>
      </table>
    </div>
  );
}

function StudentRow({ student, onOpen }) {
  const pct = percent(student.probability);
  const manyPending = student.sks_tertunda > MANY_PENDING_CREDITS;

  return (
    <tr onClick={onOpen} className="group hover:bg-blue-50/50 cursor-pointer transition">
      <td className="px-3.5 py-3 font-mono text-slate-600 font-medium whitespace-nowrap">{student.nrp}</td>
      <td className="px-3.5 py-3">
        <div className="font-bold text-slate-900 group-hover:text-[#3D73FF] transition">{student.name}</div>
      </td>
      <td className="px-3.5 py-3 text-slate-600">{student.program}</td>
      <td className="px-3.5 py-3 text-center whitespace-nowrap">
        <span className="px-2 py-0.5 rounded-md bg-slate-100 text-slate-700 font-medium text-xs">Tahun {student.tahun_studi}</span>
      </td>
      <td className="px-3.5 py-3 text-right font-medium text-slate-700 tabular">{student.sks_lulus}</td>
      <td className={`px-3.5 py-3 text-right font-medium tabular ${manyPending ? "text-red-600 font-bold" : "text-slate-600"}`}>
        {student.sks_tertunda}
      </td>
      <td className="px-3.5 py-3 text-right font-bold tabular text-slate-900">{student.ipk.toFixed(2)}</td>
      <td className="px-3.5 py-3 min-w-[160px]">
        <div className="flex items-center gap-2">
          <span className="font-bold text-xs tabular w-11 shrink-0">{pct}%</span>
          <div className="flex-1 h-2 bg-slate-100 rounded-full overflow-hidden">
            <div className={`h-full rounded-full ${RISK_STYLES[student.level].bar}`} style={{ width: `${pct}%` }}></div>
          </div>
        </div>
      </td>
      <td className="px-3.5 py-3 text-center whitespace-nowrap">
        <RiskBadge level={student.level} />
      </td>
    </tr>
  );
}
