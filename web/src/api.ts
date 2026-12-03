// What the backend sends (analyser/server.py). The timeline types are generated from the Python forms.
import type { RunSettings, Timeline } from "./types";

export type { Timeline };

export interface CallInfo {
  model: string; input_tokens: number; output_tokens: number; images: number;
  cost_usd: number; attempt: number; error?: string | null;
}

export interface StepEvent {
  t: number;
  kind: "start" | "done" | "failed" | "run_done" | "run_failed";
  step?: string;
  task?: string;
  shot?: number;
  note?: string;
  seconds?: number;
  reason?: string;
  calls?: CallInfo[];
  described?: { shot_id: number; status: string; attempts: number; failure?: string | null }[];
  shots?: { id: number; start_frame: number; end_frame: number; frames?: number[] }[];
  video?: { file: string; frames: number; fps_num: number; fps_den: number; width: number; height: number };
}

export interface RunFile {
  status: "done" | "failed"; failed_step?: string | null; reason?: string | null;
  settings: RunSettings; video: string; started?: string; shots?: number; failed_shots?: number;
  total_cost_usd?: number; total_seconds?: number;
}

export interface RunDetail {
  id: string; run: RunFile | null; timeline: Timeline | null; running: boolean;
  events: StepEvent[]; source: string | null; settings: RunSettings | null;
}

export interface RunRow {
  id: string; video: string; status: "done" | "failed" | "running" | "stopped";
  settings: RunSettings | null; started: string | null; length_s: number | null;
  shots: number | null; failed_shots: number | null; failed_step: string | null;
  reason: string | null; cost_usd: number | null; seconds: number | null;
}

async function json<T>(r: Response): Promise<T> {
  if (!r.ok) {
    let msg = `${r.status}`;
    try { msg = (await r.json()).detail ?? msg; } catch { /* not json */ }
    throw new Error(msg);
  }
  return r.json() as Promise<T>;
}

export const getRun = (id: string) => fetch(`/api/runs/${id}`).then((r) => json<RunDetail>(r));
export const listRuns = () => fetch("/api/runs").then((r) => json<RunRow[]>(r));
export const fileUrl = (id: string, path: string) => `/api/runs/${id}/files/${path}`;
export const frameUrl = (id: string, frame: number) => fileUrl(id, `frames/f-${String(frame).padStart(5, "0")}.jpg`);

export function startRun(video: File, s: Required<Pick<RunSettings, "arch" | "shot_model" | "summary_model">>) {
  const body = new FormData();
  body.append("video", video);
  body.append("arch", s.arch);
  body.append("shot_model", s.shot_model);
  body.append("summary_model", s.summary_model);
  return fetch("/api/runs", { method: "POST", body }).then((r) => json<{ id: string }>(r));
}

/** Follows a run live. Calls onEvent for every step event, onEnd once the run is over.
 *  The server sends every event from the start on each (re)connection, so onOpen clears the list. */
export function follow(id: string, onEvent: (e: StepEvent) => void, onEnd: () => void, onOpen: () => void) {
  const src = new EventSource(`/api/runs/${id}/events`);
  src.onopen = onOpen;
  src.onmessage = (m) => onEvent(JSON.parse(m.data));
  src.addEventListener("end", () => { src.close(); onEnd(); });
  return () => src.close();
}
