import { useEffect, useState } from "react";

import { clearSession } from "./api/client.js";
import { EMPTY_FILTERS } from "./constants/display.js";
import StudentDetailPage from "./pages/StudentDetailPage.jsx";
import StudentListPage from "./pages/StudentListPage.jsx";
import UploadPage from "./pages/UploadPage.jsx";

// One page app with three views: upload -> list -> detail.
export default function App() {
  const [view, setView] = useState("upload");
  const [programs, setPrograms] = useState([]);
  const [filters, setFilters] = useState(EMPTY_FILTERS); // kept here so the list looks the same after "back"
  const [selectedStudent, setSelectedStudent] = useState(null);

  useEffect(() => {
    window.scrollTo({ top: 0, behavior: "smooth" });
  }, [view]);

  function handleDataLoaded(upload) {
    setPrograms(upload.programs);
    setFilters(EMPTY_FILTERS);
    setView("list");
  }

  async function handleReset() {
    await clearSession();
    setView("upload");
  }

  function handleOpenStudent(uuid) {
    setSelectedStudent(uuid);
    setView("detail");
  }

  return (
    <main className="max-w-7xl w-full mx-auto px-4 sm:px-6 lg:px-8 py-8 sm:py-10">
      {view === "upload" && <UploadPage onDataLoaded={handleDataLoaded} />}
      {view === "list" && (
        <StudentListPage
          programs={programs}
          filters={filters}
          onFiltersChange={setFilters}
          onOpenStudent={handleOpenStudent}
          onReset={handleReset}
        />
      )}
      {view === "detail" && <StudentDetailPage studentId={selectedStudent} onBack={() => setView("list")} />}
    </main>
  );
}
