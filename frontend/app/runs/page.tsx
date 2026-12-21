"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { api, AuthError, clearToken, getToken, type RunSummary } from "@/lib/api";
import SpecForm from "@/components/SpecForm";
import StatusBadge from "@/components/StatusBadge";

export default function RunsPage() {
  const router = useRouter();
  const [runs, setRuns] = useState<RunSummary[]>([]);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      setRuns(await api.listRuns());
    } catch (err) {
      if (err instanceof AuthError) router.replace("/login");
      else setError(err instanceof Error ? err.message : "Could not load runs");
    }
  }, [router]);

  useEffect(() => {
    if (!getToken()) {
      router.replace("/login");
      return;
    }
    load();
  }, [load, router]);

  function logout() {
    clearToken();
    router.replace("/login");
  }

  return (
    <main className="mx-auto max-w-4xl space-y-8 p-6">
      <header className="flex items-center justify-between">
        <h1 className="text-2xl font-semibold">AgentForge</h1>
        <button onClick={logout} className="text-sm text-gray-600 underline">
          Log out
        </button>
      </header>

      <SpecForm onCreated={(id) => router.push(`/runs/${id}`)} />

      <section>
        <h2 className="mb-3 text-lg font-semibold">Recent runs</h2>
        {error && <p className="text-sm text-red-600">{error}</p>}
        {runs.length === 0 ? (
          <p className="text-sm text-gray-500">No runs yet.</p>
        ) : (
          <ul className="space-y-2">
            {runs.map((r) => (
              <li key={r.id}>
                <Link
                  href={`/runs/${r.id}`}
                  className="flex items-center justify-between gap-4 rounded-md border px-4 py-3 hover:bg-gray-50 dark:hover:bg-gray-900"
                >
                  <span className="font-mono text-sm">{r.id.slice(0, 8)}</span>
                  <StatusBadge status={r.status} />
                  <span className="text-sm text-gray-500">{new Date(r.created_at).toLocaleString()}</span>
                </Link>
              </li>
            ))}
          </ul>
        )}
      </section>
    </main>
  );
}
