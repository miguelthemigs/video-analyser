import { useEffect, useState } from "react";
import { getRun, type RunDetail } from "../api";
import { archName, clock, clockTenth, fps, modelName, money, started } from "../util";

/** Two runs of the same video side by side: what each setting cost and what it wrote per shot. */
export default function Compare({ a, b }: { a: string; b: string }) {
  const [runs, setRuns] = useState<[RunDetail, RunDetail] | null>(null);
  const [error, setError] = useState("");
  useEffect(() => {
    Promise.all([getRun(a), getRun(b)]).then(([x, y]) => setRuns([x, y]), (e) => setError(String(e.message ?? e)));
  }, [a, b]);
  if (error) return <main><p className="notice">These runs could not be opened: {error}</p></main>;
  if (!runs) return <main><p className="dim">Opening both runs…</p></main>;
  const [x, y] = runs;
  if (!x.timeline || !y.timeline) return <main><p className="notice">Both runs must be finished to compare them.</p></main>;
  const tx = x.timeline, ty = y.timeline;
  const rate = fps(tx.video.frame_rate);
  const name = (d: RunDetail) => `${modelName(d.timeline!.settings.shot_model)} · ${modelName(d.timeline!.settings.summary_model)}, ${archName(d.timeline!.settings.arch)}`;
  const sameCuts = tx.shots.map((s) => s.start_frame).join() === ty.shots.map((s) => s.start_frame).join();
  const ids = [...new Set([...tx.shots, ...ty.shots].map((s) => s.shot_id))].sort((p, q) => p - q);
  const row = (label: string, p: string, q: string) => (
    <tr><th className="label">{label}</th><td className="num">{p}</td><td className="num">{q}</td></tr>
  );

  return (
    <main>
      <div className="runs-head">
        <div>
          <span className="eyebrow">Compare</span>
          <h1 style={{ fontSize: 40, marginTop: 8 }}>{tx.video.file}</h1>
        </div>
        <a className="btn" href="#/runs">← All runs</a>
      </div>

      <table className="cmp-table">
        <thead><tr><th /><th><a href={`#/run/${x.id}`}>{name(x)}</a></th><th><a href={`#/run/${y.id}`}>{name(y)}</a></th></tr></thead>
        <tbody>
          {row("Started", started(x.run?.started), started(y.run?.started))}
          {row("Cost", money(tx.run.total_cost_usd), money(ty.run.total_cost_usd))}
          {row("Run time", clock(tx.run.total_seconds ?? 0), clock(ty.run.total_seconds ?? 0))}
          {row("Shots", `${tx.shots.length}`, `${ty.shots.length}`)}
          {row("Failed shots", `${tx.shots.filter((s) => s.status === "failed").length}`, `${ty.shots.filter((s) => s.status === "failed").length}`)}
          <tr><th className="label">Summary</th><td>{tx.summary?.summary ?? "–"}</td><td>{ty.summary?.summary ?? "–"}</td></tr>
        </tbody>
      </table>

      <div className="section-head" style={{ marginTop: 48 }}>
        <h2>Shot by shot</h2>
        <small>{sameCuts ? "the cuts are measured by code, so both runs have the same shots" : "the shots differ between the runs"} · amber marks a different framing or speaker</small>
      </div>
      <table className="cmp-table" data-testid="compare">
        <thead><tr><th className="label">#</th><th className="label">Time</th><th className="label">{name(x)}</th><th className="label">{name(y)}</th></tr></thead>
        <tbody>
          {ids.map((id) => {
            const p = tx.shots.find((s) => s.shot_id === id), q = ty.shots.find((s) => s.shot_id === id);
            const dp = p?.description, dq = q?.description;
            const diff = (k: "framing" | "speaker") => dp && dq && dp[k] !== dq[k];
            const cell = (d: typeof dp, other: typeof dp, s: typeof p) => !s ? <span className="dim">–</span> : !d ? <span className="amber">failed: {s.failure}</span> : (
              <>
                {d.action}
                <div className="dim" style={{ fontSize: 13, marginTop: 4 }}>
                  <span className={other && other.framing !== d.framing ? "diff" : ""}>{d.framing}</span> · <span className={other && other.speaker !== d.speaker ? "diff" : ""}>{d.speaker}</span>
                  {d.text_on_screen.length ? <> · “{d.text_on_screen.join("”, “")}”</> : null}
                </div>
              </>
            );
            return (
              <tr key={id}>
                <td className="num">{id}{diff("framing") || diff("speaker") ? <span className="amber"> •</span> : null}</td>
                <td className="num">{p ? `${clockTenth(p.start_frame / rate)}–${clockTenth(p.end_frame / rate)}` : "–"}</td>
                <td>{cell(dp, dq, p)}</td>
                <td>{cell(dq, dp, q)}</td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </main>
  );
}
