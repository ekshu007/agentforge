"use client";

import { useState, type FormEvent } from "react";
import { api } from "@/lib/api";

const EXAMPLE =
  "Build a FastAPI todo API with an in-memory store.\nEndpoints: create a todo, list todos, get a todo by id, delete a todo.\nPut the app in main.py and pytest tests in test_main.py.";

export default function SpecForm({ onCreated }: { onCreated: (id: string) => void }) {
  const [spec, setSpec] = useState(EXAMPLE);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function submit(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const run = await api.createRun(spec);
      onCreated(run.id);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not start the run");
    } finally {
      setBusy(false);
    }
  }

  return (
    <form onSubmit={submit} className="space-y-3">
      <h2 className="text-lg font-semibold">New run</h2>
      <textarea
        value={spec}
        onChange={(e) => setSpec(e.target.value)}
        rows={5}
        className="w-full rounded-md border px-3 py-2 font-mono text-sm"
      />
      {error && <p className="text-sm text-red-600">{error}</p>}
      <button
        type="submit"
        disabled={busy || spec.trim().length === 0}
        className="rounded-md bg-black px-4 py-2 text-white disabled:opacity-50"
      >
        {busy ? "Starting..." : "Run agents"}
      </button>
    </form>
  );
}
