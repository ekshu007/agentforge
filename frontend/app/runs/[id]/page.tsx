"use client";

import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { api, AuthError, getToken, type RunDetail, type Step } from "@/lib/api";
import { connectRun } from "@/lib/ws";
import AgentTimeline from "@/components/AgentTimeline";
import FileViewer from "@/components/FileViewer";
import StatusBadge from "@/components/StatusBadge";

export default function RunPage() {
  const params = useParams<{ id: string }>();
  const id = params.id;
  const router = useRouter();

  const [run, setRun] = useState<RunDetail | null>(null);
  const [steps, setSteps] = useState<Step[]>([]);
  const [status, setStatus] = useState("loading");
  const [error, setError] = useState<string | null>(null);
  const [deciding, setDeciding] = useState(false);

  useEffect(() => {
    if (!getToken()) {
      router.replace("/login");
      return;
    }
    api
      .getRun(id)
      .then(setRun)
      .catch((err) => {
        if (err instanceof AuthError) router.replace("/login");
        else setError(err instanceof Error ? err.message : "Could not load run");
      });

    setSteps([]);
    const ws = connectRun(id, (event) => {
      if (event.type === "step") {
        setSteps((prev) => [...prev, { node: event.node, data: event.data }]);
      } else {
        setStatus(event.status);
        if (event.error) setError(event.error);
      }
    });
    return () => ws.close();
  }, [id, router]);

  // the newest Coder step carries the latest file contents
  const files = useMemo(() => {
    for (let i = steps.length - 1; i >= 0; i--) {
      const contents = steps[i].data.contents;
      if (contents && typeof contents === "object") return contents as Record<string, string>;
    }
    return {};
  }, [steps]);

  async function decide(approve: boolean) {
    setDeciding(true);
    try {
      await api.approve(id, approve);
      setStatus("running");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not send decision");
    } finally {
      setDeciding(false);
    }
  }

  return (
    <main className="mx-auto max-w-6xl space-y-6 p-6">
      <Link href="/runs" className="text-sm text-gray-600 underline">
        Back to all runs
      </Link>

      <header className="flex items-center justify-between">
        <h1 className="text-2xl font-semibold">
          Run <span className="font-mono">{id.slice(0, 8)}</span>
        </h1>
        <StatusBadge status={status} />
      </header>

      {run && <pre className="whitespace-pre-wrap rounded-md border p-3 text-sm">{run.spec}</pre>}
      {error && <p className="text-sm text-red-600">{error}</p>}

      {status === "awaiting_approval" && (
        <div className="flex items-center gap-3 rounded-md border border-amber-400 p-4">
          <p className="flex-1 text-sm">Tests and review are done. Approve this result?</p>
          <button
            onClick={() => decide(true)}
            disabled={deciding}
            className="rounded-md bg-green-600 px-4 py-2 text-white disabled:opacity-50"
          >
            Approve
          </button>
          <button
            onClick={() => decide(false)}
            disabled={deciding}
            className="rounded-md bg-red-600 px-4 py-2 text-white disabled:opacity-50"
          >
            Reject
          </button>
        </div>
      )}

      <div className="grid gap-6 md:grid-cols-2">
        <AgentTimeline steps={steps} />
        <FileViewer files={files} />
      </div>
    </main>
  );
}
