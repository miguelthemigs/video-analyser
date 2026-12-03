import { useEffect, useState } from "react";
import { listRuns, type RunRow } from "../api";
import { go } from "../App";
import { archName, clock, modelName, money, started } from "../util";

function Status({ r }: { r: RunRow }) {
  if (r.status === "running") return <span className="green"><span className="led on" /> Running</span>;
  if (r.status === "stopped") return <span className="amber"><span className="led failed" /> Stopped</span>;
  if (r.status === "failed") return <span className="amber" title={r.reason ?? ""}><span className="led failed" /> {r.failed_step} failed</span>;
  if (r.failed_shots) return <span className="amber"><span className="led failed" /> {r.failed_shots} shot{r.failed_shots > 1 ? "s" : ""} failed</span>;
  return <span><span className="led done" /> Done{r.shots === 1 ? " · one take" : ""}</span>;
}

export default function Runs() {
  const [runs, setRuns] = useState<RunRow[] | null>(null);
  const [error, setError] = useState("");
  const [ticked, setTicked] = useState<string[]>([]);

  useEffect(() => {
    let alive = true;
    const load = () => listRuns().then((r) => alive && setRuns(r), (e) => alive && setError(String(e.message ?? e)));
    load();
    const id = setInterval(load, 3000); // a running row turns into a result on its own
    return () => { alive = false; clearInterval(id); };
  }, []);

  if (error) return <main><p className="notice">The runs could not be read: {error}</p></main>;
  if (!runs) return <main><p className="dim">Reading the runs…</p></main>;
  const spent = runs.reduce((n, r) => n + (r.cost_usd ?? 0), 0);
  const picked = runs.filter((r) => ticked.includes(r.id));
  const same = picked.length === 2 && picked[0].video === picked[1].video;
  const tick = (id: string) => setTicked((t) => (t.includes(id) ? t.filter((x) => x !== id) : [...t, id].slice(-2)));
  const models = (r: RunRow) => r.settings ? `${modelName(r.settings.shot_model)} · ${modelName(r.settings.summary_model)}` : "–";

  return (
    <main>
      <div className="runs-head">
        <div>
          <h1>Runs</h1>
          <p className="muted" style={{ margin: "14px 0 0" }}>Every run is saved in the runs folder. Tick two runs of the same video to compare them.</p>
        </div>
        <div className="spent"><span className="eyebrow">Spent on Claude</span><b>{money(spent)}</b></div>
      </div>

      {runs.length === 0 ? (
        <div className="compare-bar"><span className="muted">No runs yet.</span><a className="btn go" href="#/">Analyse a video →</a></div>
      ) : (
        <table className="table" data-testid="runs">
          <thead><tr>
            <th style={{ width: 40 }}><span className="sr-only" /></th>
            <th className="label">Video</th><th className="label">Started</th><th className="label">Length</th>
            <th className="label">Shots</th><th className="label">Models · shots / summary</th>
            <th className="label">Time</th><th className="label">Cost</th><th className="label">Status</th>
          </tr></thead>
          <tbody>
            {runs.map((r) => (
              <tr key={r.id} className={ticked.includes(r.id) ? "sel" : ""} onClick={() => go(`run/${r.id}`)}>
                <td onClick={(e) => e.stopPropagation()}>
                  <input type="checkbox" checked={ticked.includes(r.id)} onChange={() => tick(r.id)} aria-label={`Tick ${r.video}, ${started(r.started)}`} />
                </td>
                <td style={{ fontWeight: 500 }}>{r.video}</td>
                <td className="num dim">{started(r.started)}</td>
                <td className="num">{r.length_s != null ? clock(r.length_s) : "–"}</td>
                <td className="num">{r.shots ?? "–"}</td>
                <td className="num" title={r.settings ? archName(r.settings.arch) : ""}>{models(r)}{r.settings?.arch === "b" ? <span className="dim"> · per shot</span> : null}</td>
                <td className="num">{r.seconds != null ? clock(r.seconds) : "–"}</td>
                <td className="num">{money(r.cost_usd)}</td>
                <td><Status r={r} /></td>
              </tr>
            ))}
          </tbody>
        </table>
      )}

      {picked.length > 0 && (
        <div className="compare-bar">
          <span>
            {picked.length === 1 ? "Tick one more run of the same video." :
             same ? <>2 runs of <b>{picked[0].video}</b> selected <span className="mono dim">&nbsp; {models(picked[0])} vs {models(picked[1])}</span></> :
             <span className="amber">These are two different videos; pick two runs of the same one.</span>}
          </span>
          <button className="btn go" type="button" disabled={!same} onClick={() => go(`compare/${picked[0].id}/${picked[1].id}`)}>
            Compare 2 runs <span aria-hidden="true">→</span>
          </button>
        </div>
      )}
    </main>
  );
}
