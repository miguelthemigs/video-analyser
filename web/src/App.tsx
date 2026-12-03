import { useEffect, useState } from "react";
import { getRun, type RunDetail } from "./api";
import Compare from "./screens/Compare";
import NewAnalysis from "./screens/NewAnalysis";
import Result from "./screens/Result";
import Running from "./screens/Running";
import Runs from "./screens/Runs";

// Hash routes: #/ new analysis · #/run/<id> running or result · #/runs · #/compare/<a>/<b>
function useRoute() {
  const [hash, setHash] = useState(location.hash);
  useEffect(() => {
    const on = () => { setHash(location.hash); window.scrollTo(0, 0); };
    addEventListener("hashchange", on);
    return () => removeEventListener("hashchange", on);
  }, []);
  return hash.replace(/^#\/?/, "").split("/").filter(Boolean);
}

export const go = (path: string) => { location.hash = `#/${path}`; };

function RunPage({ id, steps }: { id: string; steps: boolean }) {
  const [run, setRun] = useState<RunDetail | null>(null);
  const [error, setError] = useState("");
  const load = () => getRun(id).then(setRun, (e) => setError(String(e.message ?? e)));
  useEffect(() => { setRun(null); load(); }, [id]); // eslint-disable-line react-hooks/exhaustive-deps
  if (error) return <main><p className="notice">This run could not be opened: {error}</p></main>;
  if (!run) return <main><p className="dim">Opening…</p></main>;
  if (run.running || !run.timeline) return <Running detail={run} onFinished={load} />;
  if (steps) return <Running detail={run} onFinished={() => go(`run/${id}`)} />; // replay of a finished run
  return <Result detail={run} />;
}

export default function App() {
  const route = useRoute();
  const [page, a, b] = route;
  const onRuns = page === "runs" || page === "compare";
  const onAnalyse = !onRuns;
  return (
    <>
      <header className="top">
        <div className="top-in">
          <a className="brand" href="#/">Video Analyser</a>
          <nav className="nav" aria-label="Main">
            <a href="#/" aria-current={onAnalyse ? "page" : undefined}>
              <span className={`led ${onAnalyse ? "on" : "off"}`} />Analyse
            </a>
            <a href="#/runs" aria-current={onRuns ? "page" : undefined}>
              <span className={`led ${onRuns ? "on" : "off"}`} />Runs
            </a>
          </nav>
          <span className="right label">Local tools · Claude API</span>
        </div>
      </header>
      {page === "run" && a ? <RunPage key={`${a}/${b ?? ""}`} id={a} steps={b === "steps"} /> :
       page === "runs" ? <Runs /> :
       page === "compare" && a && b ? <Compare a={a} b={b} /> :
       <NewAnalysis />}
    </>
  );
}
