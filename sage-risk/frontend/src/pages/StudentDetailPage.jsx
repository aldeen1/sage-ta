import { useEffect, useState } from "react";

import { getStudent } from "../api/client.js";
import LineChart from "../components/LineChart.jsx";
import RiskGauge from "../components/RiskGauge.jsx";
import ShapPanel from "../components/ShapPanel.jsx";
import StatBox from "../components/StatBox.jsx";
import { MANY_FAILED_COURSES, MANY_PENDING_CREDITS } from "../constants/display.js";

const MAX_CREDITS_PER_SEMESTER = 24;
const MAX_GPA = 4;

export default function StudentDetailPage({ studentId, onBack }) {
  const [detail, setDetail] = useState(null);
  const [loadFailed, setLoadFailed] = useState(false);

  useEffect(() => {
    let cancelled = false;
    getStudent(studentId)
      .then((result) => !cancelled && setDetail(result))
      .catch(() => !cancelled && setLoadFailed(true));
    return () => {
      cancelled = true;
    };
  }, [studentId]);

  return (
    <section id="vDetail" className="space-y-6">
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        <div className="lg:col-span-6 space-y-5">
          <div>
            <button
              id="btnBack"
              onClick={onBack}
              className="inline-flex items-center gap-2 px-3.5 py-2 rounded-xl bg-white hover:bg-slate-100 text-slate-700 border border-slate-200 text-xs font-bold transition shadow-sm"
            >
              &larr; Kembali ke Daftar Mahasiswa
            </button>
          </div>
          {loadFailed && <p className="text-sm text-red-700">Data mahasiswa gagal dimuat.</p>}
          {detail && <ProfileCard detail={detail} />}
          {detail && <TrendCharts detail={detail} />}
        </div>

        {detail && (
          <div className="lg:col-span-6">
            <div className="bg-white rounded-2xl border border-slate-200 shadow-sm p-5 sm:p-6 space-y-4">
              <div className="border-b border-slate-100 pb-3">
                <h3 className="text-base font-bold text-slate-900">Analisis Faktor Pendorong Risiko (SHAP)</h3>
                <p className="text-xs text-slate-500 mt-0.5">Dekomposisi kontribusi setiap atribut terhadap probabilitas putus studi</p>
              </div>
              <ShapPanel contributions={detail.contributions} />
            </div>
          </div>
        )}
      </div>
    </section>
  );
}

function ProfileCard({ detail }) {
  const student = detail.student;
  return (
    <div className="bg-white rounded-2xl border border-slate-200 shadow-sm p-5 space-y-4">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-slate-100 pb-4">
        <div>
          <h2 className="text-xl font-extrabold text-slate-900">{student.name}</h2>
          <p className="text-xs text-slate-500 mt-1 font-medium font-mono">
            NRP: {student.nrp} • {student.program}
          </p>
        </div>
        <div className="shrink-0">
          <RiskGauge probability={student.probability} level={student.level} />
        </div>
      </div>
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5 text-xs pt-1">
        <StatBox label="Tahun Studi" value={`Tahun ${student.tahun_studi}`} />
        <StatBox label="SKS Lulus" value={`${student.sks_lulus} SKS`} />
        <StatBox label="SKS Tertunda" value={`${student.sks_tertunda} SKS`} danger={student.sks_tertunda > MANY_PENDING_CREDITS} />
        <StatBox label="MK Gagal" value={`${detail.mk_gagal} MK`} danger={detail.mk_gagal > MANY_FAILED_COURSES} />
      </div>
    </div>
  );
}

function TrendCharts({ detail }) {
  const credits = detail.semesters.map((s) => s.sks);
  const grades = detail.semesters.map((s) => s.ip);
  return (
    <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
      <div className="bg-white rounded-2xl border border-slate-200 shadow-sm p-4">
        <div className="flex items-center justify-between mb-2">
          <h3 className="text-xs font-bold text-slate-900">Tren SKS Lulus</h3>
          <span className="text-[11px] font-bold px-2 py-0.5 rounded bg-blue-50 text-[#3D73FF]">{detail.student.sks_lulus} SKS</span>
        </div>
        <LineChart values={credits} maxValue={MAX_CREDITS_PER_SEMESTER} color="#3D73FF" />
      </div>
      <div className="bg-white rounded-2xl border border-slate-200 shadow-sm p-4">
        <div className="flex items-center justify-between mb-2">
          <h3 className="text-xs font-bold text-slate-900">Tren Nilai Semester</h3>
          <span className="text-[11px] font-bold px-2 py-0.5 rounded bg-slate-100 text-slate-800 border border-slate-200">
            IPK {detail.student.ipk.toFixed(2)}
          </span>
        </div>
        <LineChart values={grades} maxValue={MAX_GPA} color="#0ea5e9" />
      </div>
    </div>
  );
}
