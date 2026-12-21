import { API_URL, getToken } from "./api";

export type RunEvent =
  | { type: "step"; node: string; data: Record<string, unknown> }
  | { type: "status"; status: string; error?: string | null };

export function connectRun(runId: string, onEvent: (event: RunEvent) => void): WebSocket {
  const wsUrl = API_URL.replace(/^http/, "ws");
  const token = encodeURIComponent(getToken() ?? "");
  const ws = new WebSocket(`${wsUrl}/ws/runs/${runId}?token=${token}`);
  ws.onmessage = (msg) => {
    try {
      onEvent(JSON.parse(msg.data) as RunEvent);
    } catch {
      /* ignore malformed messages */
    }
  };
  return ws;
}
