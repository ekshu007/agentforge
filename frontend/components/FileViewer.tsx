"use client";

import { useState } from "react";

export default function FileViewer({ files }: { files: Record<string, string> }) {
  const names = Object.keys(files);
  const [active, setActive] = useState<string | null>(null);
  const current = active && files[active] !== undefined ? active : names[0];

  return (
    <section>
      <h2 className="mb-3 text-lg font-semibold">Generated files</h2>
      {names.length === 0 ? (
        <p className="text-sm text-gray-500">No files yet.</p>
      ) : (
        <>
          <div className="mb-2 flex flex-wrap gap-2">
            {names.map((n) => (
              <button
                key={n}
                onClick={() => setActive(n)}
                className={`rounded px-3 py-1 font-mono text-sm ${n === current ? "bg-black text-white" : "border"}`}
              >
                {n}
              </button>
            ))}
          </div>
          <pre className="max-h-[600px] overflow-auto rounded-md bg-gray-950 p-4 text-xs text-gray-100">
            <code>{files[current]}</code>
          </pre>
        </>
      )}
    </section>
  );
}
