// The red box under the drop zone. Lists each bad cell with its row and column.
export default function UploadError({ error }) {
  const issues = error.issues || [];
  const hiddenCount = (error.total || 0) - issues.length;

  return (
    <div id="uploadError" role="alert" className="rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-800">
      <strong>{error.message || "Terjadi kesalahan"}</strong>
      {issues.length > 0 && (
        <ul className="mt-2 list-disc pl-5 space-y-0.5">
          {issues.map((issue, i) => (
            <li key={i}>
              {issue.row ? `Baris ${issue.row}: ` : ""}
              {issue.column ? `${issue.column} ` : ""}
              {issue.message}
            </li>
          ))}
        </ul>
      )}
      {hiddenCount > 0 && <p className="mt-2 text-xs">Dan {hiddenCount} masalah lain.</p>}
    </div>
  );
}
