import { useEffect, useRef, useState } from "react";
import { startRun } from "../api";
import { go } from "../App";
import { clock } from "../util";

const LIMIT_S = 60;
// Claude cost per minute of video, the medians of the Part 2 runs (docs/reports), Opus summary.
const PER_MIN: Record<string, number> = { "a-sonnet": 0.27, "a-opus": 0.49, "b-sonnet": 0.37, "b-opus": 0.68 };
const MODEL = { opus: "claude-opus-5-5", sonnet: "claude-sonnet-5-5" } as const;
type M = keyof typeof MODEL;

function Seg<T extends string>({ value, options, onChange, label }:
  { value: T; options: [T, string][]; onChange: (v: T) => void; label: string }) {
  return (
    <div className="seg" role="group" aria-label={label}>
      {options.map(([v, text]) => (
        <button key={v} type="button" aria-pressed={value === v} onClick={() => onChange(v)}>{text}</button>
      ))}
    </div>
  );
}

export default function NewAnalysis() {
  const [file, setFile] = useState<File | null>(null);
  const [url, setUrl] = useState("");
  const [meta, setMeta] = useState<{ s: number; w: number; h: number } | null>(null);
  const [over, setOver] = useState(false);
  const [arch, setArch] = useState<"a" | "b">("a");
  const [shot, setShot] = useState<M>("sonnet");
  const [summary, setSummary] = useState<M>("opus");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const input = useRef<HTMLInputElement>(null);

  useEffect(() => () => { if (url) URL.revokeObjectURL(url); }, [url]);

  const pick = (f?: File | null) => {
    if (!f) return;
    setError("");
    if (!f.type.startsWith("video/") && !/\.(mp4|mov|m4v|webm|mkv)$/i.test(f.name)) {
      setError(`${f.name} is not a video file.`);
      return;
    }
    setFile(f); setMeta(null); setUrl(URL.createObjectURL(f));
  };
  const clear = () => { setFile(null); setUrl(""); setMeta(null); setError(""); if (input.current) input.current.value = ""; };

  const tooLong = meta != null && meta.s > LIMIT_S + 0.05;
  const minutes = (meta?.s ?? 0) / 60;
  const cost = PER_MIN[`${arch}-${shot}`] * minutes;
  const seconds = 25 + (meta?.s ?? 0);

  const analyse = async () => {
    if (!file) return;
    setBusy(true); setError("");
    try {
      const { id } = await startRun(file, { arch, shot_model: MODEL[shot], summary_model: MODEL[summary] });
      go(`run/${id}`);
    } catch (e) {
      setError(`The run did not start: ${(e as Error).message}`);
      setBusy(false);
    }
  };

  return (
    <main>
      <div className="new">
        <div>
          <h1>Drop a video,<br />watch it get read.</h1>
          <p className="lede">Up to 60 seconds. Code measures every frame and every sound; Claude describes
            what is in each shot and writes the summary.</p>
        </div>

        <div className="deck">
          <section
            className={`drop ${over ? "over" : ""}`}
            onClick={() => input.current?.click()}
            onDragOver={(e) => { e.preventDefault(); setOver(true); }}
            onDragLeave={() => setOver(false)}
            onDrop={(e) => { e.preventDefault(); setOver(false); pick(e.dataTransfer.files[0]); }}
          >
            <svg width="34" height="34" viewBox="0 0 34 34" fill="none" stroke="currentColor" strokeWidth="1.3" aria-hidden="true">
              <circle cx="17" cy="17" r="15.5" /><circle cx="17" cy="10" r="3" /><circle cx="17" cy="24" r="3" />
              <circle cx="10" cy="17" r="3" /><circle cx="24" cy="17" r="3" />
            </svg>
            <strong>Drop a video here, or choose a file</strong>
            <span className="label">MP4 · MOV · up to 60 s</span>
            <input ref={input} type="file" accept="video/*,.mp4,.mov,.m4v,.webm,.mkv" aria-label="Choose a video"
                   data-testid="video-input" onChange={(e) => pick(e.target.files?.[0])} />
          </section>

          {file && (
            <section className="picked">
              <video src={url} muted preload="metadata"
                     onLoadedMetadata={(e) => {
                       const v = e.currentTarget;
                       setMeta({ s: v.duration, w: v.videoWidth, h: v.videoHeight });
                     }} />
              <div>
                <div className="name">{file.name}</div>
                <div className="stats">
                  <div className="stat"><span className="label">Length</span><b>{meta ? clock(meta.s) : "…"}</b></div>
                  <div className="stat"><span className="label">Size</span><b>{meta ? `${meta.w}×${meta.h}` : "…"}</b></div>
                  <div className="stat"><span className="label">File</span><b>{(file.size / 1e6).toFixed(1)} MB</b></div>
                </div>
              </div>
              <button className="x" type="button" onClick={clear} aria-label="Remove this video">×</button>
            </section>
          )}

          <section>
            <div className="setting">
              <span className="label">Shot calls</span>
              <Seg label="Shot calls" value={arch} onChange={setArch}
                   options={[["a", "One call, all shots"], ["b", "One call per shot"]]} />
              <span className="hint">{arch === "a" ? "The default: as good on our tests, 31% cheaper." : "Quality mode: each shot read on its own."}</span>
            </div>
            <div className="setting">
              <span className="label">Shot model</span>
              <Seg label="Shot model" value={shot} onChange={setShot} options={[["sonnet", "Sonnet"], ["opus", "Opus"]]} />
            </div>
            <div className="setting">
              <span className="label">Summary</span>
              <Seg label="Summary model" value={summary} onChange={setSummary} options={[["opus", "Opus"], ["sonnet", "Sonnet"]]} />
            </div>
          </section>

          {(error || tooLong) && (
            <section><p className="notice" role="alert" style={{ margin: 0 }}>
              {error || `This video is ${clock(meta!.s)} long; the limit is 60 seconds.`}
            </p></section>
          )}

          <section className="go-row">
            <span className="mono dim" title="From the median cost per minute of the Part 2 runs">
              {meta && !tooLong ? `≈ ${clock(seconds)} · ≈ $${Math.max(cost, 0.01).toFixed(2)}` : "Choose a video to see time and cost"}
            </span>
            <button className="btn go" type="button" disabled={!file || !meta || tooLong || busy} onClick={analyse}>
              {busy ? "Uploading…" : "Analyse"} <span aria-hidden="true">→</span>
            </button>
          </section>
        </div>
      </div>
    </main>
  );
}
