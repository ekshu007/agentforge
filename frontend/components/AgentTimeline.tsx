import type { Step } from "@/lib/api";

const LABELS: Record<string, string> = {
  planner: "Planner",
  coder: "Coder",
  tester: "Tester (Docker sandbox)",
  reviewer: "Reviewer",
  human_approval: "Human approval",
};

function summarize(step: Step): string {
  const d = step.data;
  switch (step.node) {
    case "planner": {
      const plan = d.plan as { files?: { path: string }[] } | undefined;
      const files = plan?.files ?? [];
      return `Planned ${files.length} files: ${files.map((f) => f.path).join(", ")}`;
    }
    case "coder":
      return `Wrote ${((d.files as string[] | undefined) ?? []).join(", ")}`;
    case "tester": {
      const lines = String(d.test_results ?? "").trim().split("\n");
      return `Attempt ${String(d.iteration ?? "?")}: ${lines[lines.length - 1] ?? ""}`;
    }
    case "reviewer":
      return `${d.review_approved ? "Approved" : "Rejected"}: ${String(d.review_notes ?? "")}`;
    case "human_approval":
      if (d.waiting) return "Waiting for your approval";
      return d.human_approved ? "Approved by you" : "Rejected by you";
    default:
      return JSON.stringify(d).slice(0, 200);
  }
}

function tone(step: Step): string {
  const d = step.data;
  if (step.node === "tester") return d.tests_passed ? "border-green-500" : "border-red-500";
  if (step.node === "reviewer") return d.review_approved ? "border-green-500" : "border-amber-500";
  if (step.node === "human_approval" && !d.waiting) return d.human_approved ? "border-green-500" : "border-red-500";
  return "border-gray-300";
}

export default function AgentTimeline({ steps }: { steps: Step[] }) {
  return (
    <section>
      <h2 className="mb-3 text-lg font-semibold">Agent timeline</h2>
      {steps.length === 0 ? (
        <p className="text-sm text-gray-500">Waiting for the first agent...</p>
      ) : (
        <ol className="space-y-3">
          {steps.map((s, i) => (
            <li key={i} className={`rounded-md border-l-4 ${tone(s)} bg-gray-50 p-3 dark:bg-gray-900`}>
              <p className="text-sm font-semibold">{LABELS[s.node] ?? s.node}</p>
              <p className="break-words text-sm text-gray-600 dark:text-gray-300">{summarize(s)}</p>
            </li>
          ))}
        </ol>
      )}
    </section>
  );
}
