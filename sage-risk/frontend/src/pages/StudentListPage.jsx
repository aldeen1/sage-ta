import { useEffect, useState } from "react";

import { getStudents } from "../api/client.js";
import StudentFilters from "../components/StudentFilters.jsx";
import StudentTable from "../components/StudentTable.jsx";
import SummaryTiles from "../components/SummaryTiles.jsx";

const SEARCH_DELAY_MS = 200;

export default function StudentListPage({ programs, filters, onFiltersChange, onOpenStudent, onReset }) {
  const [data, setData] = useState(null);
  const [loadFailed, setLoadFailed] = useState(false);
  const [searchText, setSearchText] = useState(filters.q);

  function updateFilters(changes) {
    onFiltersChange((current) => ({ ...current, ...changes }));
  }

  // send the search text only after the user stops typing for a moment
  useEffect(() => {
    if (searchText === filters.q) return;
    const timer = setTimeout(() => updateFilters({ q: searchText }), SEARCH_DELAY_MS);
    return () => clearTimeout(timer);
  }, [searchText]); // eslint-disable-line react-hooks/exhaustive-deps

  // fetch the list again whenever a filter or the sort order changes
  useEffect(() => {
    let cancelled = false;
    getStudents(filters)
      .then((result) => {
        if (!cancelled) {
          // remember the sort order these rows were fetched with, so the arrow always matches the rows
          setData({ ...result, sort: filters.sort, dir: filters.dir });
          setLoadFailed(false);
        }
      })
      .catch(() => {
        if (!cancelled) setLoadFailed(true);
      });
    return () => {
      cancelled = true;
    };
  }, [filters]);

  function handleSort(key) {
    if (filters.sort === key) {
      updateFilters({ dir: filters.dir === "desc" ? "asc" : "desc" });
    } else {
      updateFilters({ sort: key, dir: "desc" });
    }
  }

  return (
    <section id="vList" className="space-y-6">
      {data && <SummaryTiles summary={data.summary} onSelectRisk={(risk) => updateFilters({ risk })} />}

      <div className="bg-white rounded-2xl border border-slate-200/90 shadow-sm overflow-hidden">
        <StudentFilters
          programs={programs}
          searchText={searchText}
          onSearchTextChange={setSearchText}
          risk={filters.risk}
          program={filters.program}
          onFilterChange={updateFilters}
          shown={data?.shown ?? 0}
          total={data?.summary.total ?? 0}
          onReset={onReset}
        />
        <div className="px-4 py-2.5 bg-blue-50/50 border-b border-slate-200/80 flex items-center gap-2 text-xs text-slate-600">
          <span className="inline-block w-2 h-2 rounded-full bg-[#3D73FF] shrink-0"></span>
          <span>Klik salah satu baris mahasiswa untuk membuka analisis faktor risiko dan profil detail per semester.</span>
        </div>
        {loadFailed && <p className="px-6 py-4 text-sm text-red-700">Daftar mahasiswa gagal dimuat. Coba unggah ulang data.</p>}
        {data && (
          <StudentTable
            students={data.students}
            sort={data.sort}
            dir={data.dir}
            onSort={handleSort}
            onOpenStudent={onOpenStudent}
          />
        )}
      </div>
    </section>
  );
}
