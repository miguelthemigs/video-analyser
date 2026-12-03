import { useEffect, useMemo, useRef, useState } from "react";
import { follow, frameUrl, type RunDetail, type StepEvent } from "../api";
import type { RunSettings } from "../types";
import { clock, modelName, thousands } from "../util";

type State = "waiting" | "running" | "done" | "failed";
interface Strip { key: string; name: string; state: State; val: string; seconds?: number; startT?: number }

const NAMES: Record<string, string> = {
  prepare: "Prepare", cuts: "TransNet", ffmpeg: "ffmpeg", speech: "Parakeet", sounds: "PANNs",
  beats: "librosa", merge: "Merge", frames: "Frames", describe_all: "All shots", summary: "Summary",
  end: "File", shots: "Shots",
};
const COLOURS: Record<State, string> = { done: "var(--done)", running: "var(--green)", failed: "var(--amber)", waiting: "transparent" };
const FILL: Record<State, number> = { done: 100, running: 62, failed: 34, waiting: 0 };

const keyOf = (e: StepEvent) => (e.step === "describe_shot" ? `shot-${e.shot}` : e.step!);
const nameOf = (key: string) => (key.startsWith("shot-") ? `Shot ${key.slice(5)}` : NAMES[key] ?? key);
const MANY = 7; // more shot strips than this: label them S1, S2… so they fit
const tokens = (e: StepEvent) => (e.calls ?? []).reduce((n, c) => n + c.input_tokens + c.output_tokens, 0);

/** The short readout under a strip's meter, from the step's own note. */
function readout(e: StepEvent): string {
  const n = (e.note ?? "").replace(/ \(.*\)$/, "");
  switch (e.step) {
    case "prepare": return e.video ? `${e.video.frames} frames` : "ready";
    case "ffmpeg": return "loudness";
    case "sounds": return n.replace("tags", "sounds");
    case "describe_shot": {
      const d = e.described?.[0];
      if (d?.status === "failed") return "failed";
      return d && d.attempts > 1 ? `retried · ${thousands(tokens(e))} tk` : `${thousands(tokens(e))} tk`;
    }
    case "describe_all": return `${thousands(tokens(e))} tk`;
    case "summary": return e.note === "ok" ? `${thousands(tokens(e))} tk` : e.note || "–";
    case "end": return "saved";
    default: return n || "done";
  }
}

function logLine(e: StepEvent, shots: number): { text: string; tone?: "amber" | "green" } | null {
  if (e.kind === "run_done") return { text: "timeline.json written", tone: "green" };
  if (e.kind === "run_failed") return { text: `${e.step} failed · ${e.reason}`, tone: "amber" };
  if (e.kind === "failed") return { text: `${nameOf(keyOf(e))} failed · ${e.reason}`, tone: "amber" };
  if (e.kind === "start") {
    if (e.step === "prepare") return { text: "prepare · a steady-rate copy and the audio" };
    if (e.step === "cuts") return { text: "5 measuring tools started" };
    if (e.step === "describe_all") return { text: `Claude · one call for all ${shots} shots started` };
    if (e.step === "describe_shot" && e.shot === 1) return { text: `Claude · ${shots} shot calls started, at once` };
    if (e.step === "summary") return { text: "Claude · summary started" };
    return null;
  }
  if (e.step === "describe_shot") {
    const d = e.described?.[0];
    if (d?.status === "failed") return { text: `shot ${e.shot} failed · ${d.failure}`, tone: "amber" };
    return { text: `shot ${e.shot} · ${d && d.attempts > 1 ? "rejected once, retried, " : ""}ok · ${thousands(tokens(e))} tk`, tone: d && d.attempts > 1 ? "amber" : undefined };
  }
  if (e.step === "describe_all") {
    const bad = (e.described ?? []).filter((d) => d.status === "failed").length;
    return { text: `all shots · ${(e.described ?? []).length - bad} ok${bad ? `, ${bad} failed` : ""} · ${thousands(tokens(e))} tk`, tone: bad ? "amber" : undefined };
  }
  if (e.step === "end") return null;
  if (e.step === "ffmpeg") return { text: "ffmpeg · loudness, silence and black frames" };
  return { text: `${nameOf(e.step!)} · ${(e.note ?? "").replace(/ \(.*\)$/, "") || readout(e)}` };
}

function Meter({ s, now }: { s: Strip; now: number }) {
  const running = s.state === "running";
  const secs = running && s.startT != null ? Math.max(0, now - s.startT) : s.seconds;
  return (
    <div className="strip" aria-label={`${s.name}, ${s.state}${s.val ? `, ${s.val}` : ""}`} data-state={s.state} data-key={s.key}>
      <span className={`led ${s.state === "waiting" ? "off" : s.state}`} />
      <span className="label">{s.name}</span>
      <div className="meter"><span style={{ height: `${FILL[s.state]}%`, background: COLOURS[s.state] }} /></div>
      <span className="val" style={{ color: s.state === "failed" ? "var(--amber)" : undefined }}>
        {s.state === "waiting" ? "–" : running ? (s.key.startsWith("shot") || s.key === "describe_all" || s.key === "summary" ? "writing" : "measuring") : s.val}
      </span>
      <span className="time" style={{ color: running ? "var(--green)" : s.state === "failed" ? "var(--amber)" : undefined }}>
        {s.state === "waiting" ? "waiting" : secs != null ? `${secs.toFixed(1)} s` : ""}
      </span>
    </div>
  );
}

export default function Running({ detail, onFinished }: { detail: RunDetail; onFinished: () => void }) {
  const [events, setEvents] = useState<StepEvent[]>([]);
  const [ended, setEnded] = useState(false);
  const [now, setNow] = useState(0);
  const offset = useRef<number | null>(null); // client time at t = 0 of the run
  const settings: Partial<RunSettings> = detail.settings ?? detail.run?.settings ?? {};
  const arch = settings.arch ?? "a";

  useEffect(() => {
    setEvents([]); setEnded(false); offset.current = null;
    return follow(detail.id, (e) => {
      if (offset.current == null || detail.running) offset.current = performance.now() - e.t * 1000;
      setEvents((xs) => [...xs, e]);
    }, () => setEnded(true), () => setEvents([]));
  }, [detail.id, detail.running]);

  const finished = events.find((e) => e.kind === "run_done" || e.kind === "run_failed");
  useEffect(() => {
    if (finished || ended || offset.current == null) return;
    const id = setInterval(() => setNow((performance.now() - offset.current!) / 1000), 200);
    return () => clearInterval(id);
  }, [finished, ended, events.length > 0]); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    if (finished?.kind === "run_done" && detail.running) {
      const id = setTimeout(onFinished, 1200);
      return () => clearTimeout(id);
    }
  }, [finished, detail.running, onFinished]);

  const view = useMemo(() => {
    const strips = new Map<string, Strip>();
    const add = (key: string) => strips.set(key, { key, name: nameOf(key), state: "waiting", val: "" });
    ["prepare", "cuts", "ffmpeg", "speech", "sounds", "beats", "merge", "frames"].forEach(add);
    let shotList: { id: number; frames?: number[] }[] = [];
    let video: StepEvent["video"];
    for (const e of events) {
      if (e.shots) shotList = e.shots;
      if (e.video) video = e.video;
    }
    if (arch === "a") add("describe_all");
    else (shotList.length ? shotList.map((s) => `shot-${s.id}`) : ["shots"]).forEach(add);
    add("summary"); add("end");
    let cost = 0, toks = 0, callsDone = 0;
    for (const e of events) {
      if (e.kind === "run_failed" && e.step && strips.has(e.step)) {
        const s = strips.get(e.step)!;
        if (s.state !== "done") { s.state = "failed"; s.val = "failed"; }
        continue;
      }
      if (!e.step || !strips.has(keyOf(e))) continue;
      const s = strips.get(keyOf(e))!;
      if (e.kind === "start") { s.state = "running"; s.startT = e.t; }
      if (e.kind === "failed") { s.state = "failed"; s.val = "failed"; s.seconds = s.startT != null ? e.t - s.startT : undefined; }
      if (e.kind === "done") {
        s.state = e.described?.some((d) => d.status === "failed") && e.step === "describe_shot" ? "failed" : "done";
        s.val = readout(e); s.seconds = e.seconds;
        for (const c of e.calls ?? []) { cost += c.cost_usd; toks += c.input_tokens + c.output_tokens; }
        if (e.step === "describe_shot" || e.step === "describe_all") callsDone += 1;
      }
    }
    const frames = shotList.flatMap((s) => (s.frames ?? []).map((f) => ({ shot: s.id, f })));
    const shotCount = shotList.length;
    const log = events.map((e) => ({ t: e.t, line: logLine(e, shotCount) }))
      .filter((x) => x.line) as { t: number; line: { text: string; tone?: string } }[];
    return { strips, frames, cost, toks, callsDone, shotCount, video, log };
  }, [events, arch]);

  const s = (k: string) => view.strips.get(k)!;
  const shotStrips = [...view.strips.values()].filter((x) => x.key.startsWith("shot"));
  const claudeStrips = arch === "a" ? [s("describe_all")]
    : shotStrips.map((x) => (shotStrips.length > MANY && x.key.startsWith("shot-") ? { ...x, name: `S${x.key.slice(5)}` } : x));
  const banks = [
    { name: "Prepare", note: "steady copy", strips: [s("prepare")] },
    { name: "Measure", note: "5 tools at once", strips: ["cuts", "ffmpeg", "speech", "sounds", "beats"].map(s) },
    { name: "Code", note: "in order", strips: [s("merge"), s("frames")] },
    { name: "Claude", note: arch === "a" ? "one call, all shots" : "one call per shot, at once", strips: claudeStrips },
    { name: "Finish", note: "summary, then the file", strips: [s("summary"), s("end")] },
  ];
  const elapsed = finished ? finished.t : now;
  const failed = events.find((e) => e.kind === "run_failed");
  const stopped = ended && !finished;
  const file = view.video?.file ?? detail.run?.video ?? detail.id;

  return (
    <main>
      <div className="run-head">
        <div className="stat">
          <span className="eyebrow">Elapsed</span>
          <span className="counter" data-testid="elapsed">{clock(elapsed)}</span>
        </div>
        <div>
          <div className="run-title">
            <span className={`led ${failed || stopped ? "failed" : finished ? "done" : "on"}`} />
            {failed ? "Stopped at" : stopped ? "Stopped:" : finished ? "Analysed" : "Analysing"} {file}
          </div>
          <div className="stats">
            <div className="stat"><span className="label">Cost so far</span><b>${view.cost.toFixed(2)}</b></div>
            <div className="stat"><span className="label">Tokens</span><b>{thousands(view.toks)}</b></div>
            <div className="stat"><span className="label">{arch === "a" ? "Claude calls" : "Shot calls"}</span>
              <b>{arch === "a" ? `${view.callsDone} of 1 done` : `${view.callsDone} of ${view.shotCount || "?"} done`}</b></div>
            <div className="stat"><span className="label">Models · shots / summary</span>
              <b>{modelName(settings.shot_model)} · {modelName(settings.summary_model)}</b></div>
          </div>
        </div>
      </div>

      <div className="console" data-testid="console">
        {banks.map((b) => (
          <div className="bank" key={b.name} style={{ flex: `${Math.max(b.strips.length, 1.4)} 1 0` }}>
            <div className="bank-head"><span className="label">{b.name}</span><small>{b.note}</small></div>
            <div className="strips">{b.strips.map((x) => <Meter key={x.key} s={x} now={now} />)}</div>
          </div>
        ))}
      </div>
      <div className="legend">
        <span><span className="led done" />Done</span>
        <span><span className="led on" />Running</span>
        <span><span className="led failed" />Retry or failed</span>
        <span><span className="led off" />Waiting</span>
        <span className="note">Read left to right. Strips in one bank run at the same time.</span>
      </div>

      {failed && (
        <div className="done-bar" role="alert">
          <span className="amber">{failed.step} failed: {failed.reason}</span>
          <a className="btn" href="#/">Try another video</a>
        </div>
      )}
      {stopped && (
        <div className="done-bar" role="alert">
          <span className="amber">This run stopped: the server was closed while it ran.</span>
          <a className="btn" href="#/">Analyse again</a>
        </div>
      )}
      {finished?.kind === "run_done" && (
        <div className="done-bar">
          <span className="green">Done in {clock(finished.t)}{detail.running ? " · opening the result" : ""}</span>
          <button className="btn go" type="button" onClick={onFinished}>Open the result →</button>
        </div>
      )}

      <div className="below">
        <section>
          <div className="section-head"><h2>Frames</h2>
            <small>{view.frames.length ? `${view.frames.length} sent to Claude · first, middle and last of each shot, near-duplicates removed` : "picked after the merge"}</small>
          </div>
          {view.frames.length ? (
            <div className="frames">
              {view.frames.map(({ shot, f }) => (
                <figure key={`${shot}-${f}`}>
                  <img src={frameUrl(detail.id, f)} alt={`Shot ${shot}, frame ${f}`} loading="lazy" />
                  <figcaption>S{shot} · {f}</figcaption>
                </figure>
              ))}
            </div>
          ) : <p className="empty">No frames yet.</p>}
        </section>
        <section>
          <div className="section-head"><h2>Log</h2></div>
          <ol className="log" data-testid="log">
            {view.log.map((x, i) => (
              <li key={i}><span className="t">{clock(x.t)}</span>
                <span className={x.line.tone}>{x.line.text}</span></li>
            ))}
          </ol>
        </section>
      </div>
    </main>
  );
}
