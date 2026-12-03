import { Fragment, useEffect, useMemo, useRef, useState } from "react";
import { fileUrl, frameUrl, type RunDetail } from "../api";
import type { ShotResult, Timeline, TranscriptWord } from "../types";
import { archName, clock, clockFine, clockTenth, fps, modelName, money, shotsLabel } from "../util";

const cap = (s: string) => s.charAt(0).toUpperCase() + s.slice(1);

function niceStep(total: number) {
  for (const s of [1, 2, 3, 5, 6, 10, 15, 20, 30]) if (total / s <= 6) return s;
  return 60;
}

interface Sentence { id: number; start: number; end: number; text: string; shots: number[]; crosses: boolean }

function sentences(words: TranscriptWord[]): Sentence[] {
  const out = new Map<number, Sentence>();
  for (const w of words) {
    const s = out.get(w.sentence ?? 0);
    if (!s) out.set(w.sentence ?? 0, { id: w.sentence ?? 0, start: w.start_frame, end: w.end_frame, text: w.text,
      shots: [...(w.shots ?? [])], crosses: !!w.crosses_cut });
    else {
      s.end = w.end_frame; s.text += ` ${w.text}`; s.crosses ||= !!w.crosses_cut;
      for (const id of w.shots ?? []) if (!s.shots.includes(id)) s.shots.push(id);
    }
  }
  return [...out.values()].sort((a, b) => a.start - b.start);
}

function TrackSheet({ tl, frame, seek }: { tl: Timeline; frame: number; seek: (f: number) => void }) {
  const N = tl.video.frames;
  const rate = fps(tl.video.frame_rate);
  const total = N / rate;
  const x = (f: number) => `${(Math.min(Math.max(f, 0), N) / N) * 100}%`;
  const w = (a: number, b: number) => `${((Math.min(b, N) - Math.max(a, 0)) / N) * 100}%`;
  const step = niceStep(total);
  const majors: number[] = []; for (let s = 0; s <= total + 1e-6; s += step) majors.push(s);
  const minors: number[] = []; for (let s = 0; s <= total + 1e-6; s += step / 4) minors.push(s);
  const a = tl.audio;
  const loud = useMemo(() => {
    const pts = a.loudness ?? [];
    const buckets = Math.min(160, pts.length);
    if (!buckets) return [];
    const out: { f0: number; f1: number; v: number }[] = [];
    for (let i = 0; i < buckets; i++) {
      const f0 = (i / buckets) * N, f1 = ((i + 1) / buckets) * N;
      const inside = pts.filter((p) => p.frame >= f0 && p.frame < f1);
      const v = inside.length ? Math.max(...inside.map((p) => p.lufs)) : -70;
      out.push({ f0, f1, v });
    }
    return out;
  }, [a.loudness, N]);
  const sents = useMemo(() => sentences(tl.transcript ?? []), [tl.transcript]);
  const peak = Math.max(-70, ...loud.map((l) => l.v));
  const onLane = (e: React.MouseEvent<HTMLDivElement>) => {
    const r = e.currentTarget.getBoundingClientRect();
    seek(Math.round(((e.clientX - r.left) / r.width) * N));
  };
  const playhead = <span className="playhead" style={{ left: x(frame) }} />;
  const lane = (label: string, body: React.ReactNode, cls = "") => (
    <div className="sheet-row">
      <span className="label">{label}</span>
      <div className={`lane ${cls}`} onClick={onLane}>{body}{playhead}</div>
    </div>
  );

  return (
    <div className="sheet" data-testid="track-sheet">
      <div className="sheet-row">
        <span />
        <div className="lane scale">
          {majors.map((s) => <span key={`l${s}`} className="tick-label" style={{ left: x(s * rate) }}>{clock(s)}</span>)}
          {minors.map((s) => <span key={`t${s}`} className={`tick ${majors.includes(s) ? "major" : ""}`} style={{ left: x(s * rate) }} />)}
        </div>
      </div>
      <div className="sheet-row">
        <span className="label">Shots</span>
        <div className="lane" style={{ background: "none" }}>
          {tl.shots.map((s) => (
            <button key={s.shot_id} type="button" title={s.description?.action ?? s.failure ?? ""}
                    className={`shot-box ${frame >= s.start_frame && frame < s.end_frame ? "now" : ""} ${s.status === "failed" ? "failed" : ""}`}
                    style={{ left: x(s.start_frame), width: `calc(${w(s.start_frame, s.end_frame)} - 2px)` }}
                    onClick={() => seek(s.start_frame)}>{s.shot_id}</button>
          ))}
          {playhead}
        </div>
      </div>
      {lane("Speech", sents.map((s) => <span key={s.id} className="bar" style={{ left: x(s.start), width: w(s.start, s.end) }} title={s.text} />))}
      {lane("Music", (a.music ?? []).map((m) => <span key={m.id} className="bar music" style={{ left: x(m.start_frame), width: w(m.start_frame, m.end_frame) }} title={m.label} />))}
      {lane("Effects", (a.effects ?? []).map((m) => <span key={m.id} className="bar fx" style={{ left: x(m.start_frame), width: w(m.start_frame, m.end_frame) }} title={m.label}>{m.label}</span>))}
      {lane("Silence", (a.silences ?? []).map((m) => <span key={m.id} className="bar quiet" style={{ left: x(m.start_frame), width: w(m.start_frame, m.end_frame) }} title="silence" />))}
      {(a.black ?? []).length > 0 && lane("Black", (a.black ?? []).map((m) => <span key={m.id} className="bar quiet" style={{ left: x(m.start_frame), width: w(m.start_frame, m.end_frame) }} title="black frames" />))}
      {lane("Beats", (a.beats ?? []).map((b) => <span key={b} className="beat" style={{ left: x(b) }} />))}
      {lane("Loudness", loud.map((l, i) => {
        // scaled to this clip: the loudest moment fills the lane, 40 dB below it is empty
        const h = Math.max(0.04, Math.min(1, (l.v - (peak - 40)) / 40));
        return <span key={i} className={`loud ${l.v < peak - 20 ? "low" : ""}`} style={{ left: x(l.f0), width: `calc(${w(l.f0, l.f1)} - 1px)`, height: `${h * 100}%` }} />;
      }), "tall")}
    </div>
  );
}

function ShotRow({ s, tl, id, open, now, toggle }: { s: ShotResult; tl: Timeline; id: string; open: boolean; now: boolean; toggle: () => void }) {
  const rate = fps(tl.video.frame_rate);
  const d = s.description;
  const sounds = [...(tl.audio.music ?? []), ...(tl.audio.effects ?? [])]
    .filter((m) => m.start_frame < s.end_frame && m.end_frame > s.start_frame).map((m) => m.label);
  return (
    <>
      <tr className={`row ${open ? "open" : ""} ${now ? "now" : ""}`} onClick={toggle} aria-expanded={open}>
        <td className="mono">{s.shot_id}</td>
        <td className="mono">{clockTenth(s.start_frame / rate)}–{clockTenth(s.end_frame / rate)}</td>
        <td>{d ? d.action : <span className="amber">failed: {s.failure}</span>}</td>
        <td className="muted">{d ? cap(d.framing) : "–"}</td>
      </tr>
      {open && (
        <tr className="detail"><td colSpan={4}>
          {(s.frames ?? []).length > 0 && (
            <div className="detail-frames">
              {(s.frames ?? []).slice(0, 3).map((f) => <img key={f} className="plate-img" src={frameUrl(id, f)} alt={`frame ${f}`} />)}
            </div>
          )}
          <dl className="detail-kv">
            {d && <>
              <dt>Location</dt><dd>{d.location}</dd>
              <dt>Subjects</dt><dd>{d.subjects}</dd>
              <dt>Speaker</dt><dd>{cap(d.speaker)}</dd>
              <dt>Text on screen</dt><dd className={d.text_on_screen.length ? "" : "dim"}>{d.text_on_screen.length ? d.text_on_screen.map((t) => `“${t}”`).join(", ") : "None"}</dd>
            </>}
            <dt>Sounds</dt><dd className={sounds.length ? "" : "dim"}>{sounds.length ? [...new Set(sounds)].join(", ") : "None found"}</dd>
            <dt>Frames</dt><dd className="mono">{s.start_frame} – {s.end_frame - 1}</dd>
            {s.attempts > 1 && <><dt>Attempts</dt><dd className="amber">{s.attempts} (first answer rejected by a check)</dd></>}
          </dl>
        </td></tr>
      )}
    </>
  );
}

export default function Result({ detail }: { detail: RunDetail }) {
  const tl = detail.timeline!;
  const rate = fps(tl.video.frame_rate);
  const N = tl.video.frames;
  const video = useRef<HTMLVideoElement>(null);
  const [t, setT] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [open, setOpen] = useState<number | null>(null);
  const frame = Math.min(N - 1, Math.floor(t * rate + 1e-6));
  const current = tl.shots.find((s) => frame >= s.start_frame && frame < s.end_frame);

  useEffect(() => { // smooth counter while playing
    if (!playing) return;
    let id = 0;
    const tick = () => { if (video.current) setT(video.current.currentTime); id = requestAnimationFrame(tick); };
    id = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(id);
  }, [playing]);

  const seek = (f: number) => {
    const v = video.current;
    const s = Math.max(0, Math.min(N - 1, f)) / rate + 0.001;
    if (v) v.currentTime = s;
    setT(s);
  };
  const toggle = () => { const v = video.current; if (!v) return; if (v.paused) v.play(); else v.pause(); };
  const sum = tl.summary;
  const sents = useMemo(() => sentences(tl.transcript ?? []), [tl.transcript]);
  const failedShots = tl.shots.filter((s) => s.status === "failed").length;

  return (
    <main>
      <div className="res-head">
        <div>
          <h1>{tl.video.file}</h1>
          <div className="stats">
            <div className="stat"><span className="label">Length</span><b>{clock(N / rate)}</b></div>
            <div className="stat"><span className="label">Shots</span><b>{tl.shots.length}{failedShots ? <span className="amber"> · {failedShots} failed</span> : null}</b></div>
            <div className="stat"><span className="label">Run time</span><b>{clock(tl.run.total_seconds ?? 0)}</b></div>
            <div className="stat"><span className="label">Cost</span><b>{money(tl.run.total_cost_usd)}</b></div>
            <div className="stat"><span className="label">Models</span><b>{modelName(tl.settings.shot_model)} · {modelName(tl.settings.summary_model)}</b></div>
            <div className="stat"><span className="label">Calls</span><b>{archName(tl.settings.arch)}</b></div>
          </div>
        </div>
        <div style={{ display: "flex", gap: 12 }}>
        <a className="btn" href={`#/run/${detail.id}/steps`}>Steps as they ran</a>
        <a className="btn" href={fileUrl(detail.id, "timeline.json")} download={`${tl.video.file.replace(/\.[^.]+$/, "")}-timeline.json`}>
          <span aria-hidden="true">↓</span> timeline.json
        </a>
        </div>
      </div>

      <div className="res-top">
        <div>
          <div className="plate">
            {detail.source && (
              <video ref={video} src={fileUrl(detail.id, detail.source)} preload="auto" playsInline
                     onClick={toggle} onPlay={() => setPlaying(true)} onPause={() => setPlaying(false)}
                     onEnded={() => setPlaying(false)} onSeeked={(e) => setT(e.currentTarget.currentTime)}
                     onTimeUpdate={(e) => { if (!playing) setT(e.currentTarget.currentTime); }} data-testid="player" />
            )}
            <span className="tag label">{current ? `Shot ${current.shot_id}${current.description ? ` · ${current.description.location}` : ""}` : ""}</span>
          </div>
          <div className="transport">
            <button className="play" type="button" onClick={toggle} aria-label={playing ? "Pause" : "Play"}>
              {playing
                ? <svg width="14" height="16" viewBox="0 0 14 16" aria-hidden="true"><rect width="4" height="16" fill="currentColor" /><rect x="10" width="4" height="16" fill="currentColor" /></svg>
                : <svg width="14" height="16" viewBox="0 0 14 16" aria-hidden="true"><path d="M0 0 14 8 0 16Z" fill="currentColor" /></svg>}
            </button>
            <span className="clock">{clockFine(t)}</span>
            <span className="mono dim">of {clockFine(N / rate)} · frame {frame}</span>
          </div>
        </div>

        <div className="side">
          <section>
            <h2>Summary</h2>
            {sum ? <p>{sum.summary}</p> : <p className="amber">No summary ({tl.summary_status}).</p>}
          </section>
          {sum && <section>
            <h2>Structure</h2>
            <dl className="kv">
              <dt>Beginning</dt><dd>{shotsLabel(sum.structure.beginning)}</dd>
              <dt>Middle</dt><dd>{shotsLabel(sum.structure.middle)}</dd>
              <dt>End</dt><dd>{shotsLabel(sum.structure.end)}</dd>
            </dl>
          </section>}
          {sum && sum.locations.length > 0 && <section>
            <h2>Locations</h2>
            <dl className="kv">
              {sum.locations.map((l, i) => <Fragment key={i}><dt>{l.name}</dt><dd>{shotsLabel(l.shot_ids)}</dd></Fragment>)}
            </dl>
          </section>}
        </div>
      </div>

      <div className="sheet-wrap">
        <div className="section-head"><h2>Track sheet</h2>
          <small>every time on this sheet comes from code · click a shot or a lane to jump there</small></div>
        <TrackSheet tl={tl} frame={frame} seek={seek} />
      </div>

      <div className="res-bottom">
        <section>
          <h2>Shots</h2>
          <table className="shots-table" data-testid="shots">
            <thead><tr><th className="label">#</th><th className="label">Time</th><th className="label">Action</th><th className="label">Framing</th></tr></thead>
            <tbody>
              {tl.shots.map((s) => (
                <ShotRow key={s.shot_id} s={s} tl={tl} id={detail.id} open={open === s.shot_id}
                         now={current?.shot_id === s.shot_id}
                         toggle={() => { setOpen(open === s.shot_id ? null : s.shot_id); seek(s.start_frame); }} />
              ))}
            </tbody>
          </table>
        </section>
        <section>
          <h2>Transcript</h2>
          {sents.length ? (
            <ol className="transcript">
              {sents.map((s) => (
                <li key={s.id} onClick={() => seek(s.start)}>
                  <span className="when">{clockFine(s.start / rate).slice(0, 7)}</span>
                  <div>
                    <div>{s.text}</div>
                    <div className={`where ${s.crosses ? "amber" : ""}`}>{shotsLabel(s.shots)}{s.crosses ? " · spoken across a cut" : ""}</div>
                  </div>
                </li>
              ))}
            </ol>
          ) : <p className="empty">No speech found.</p>}
        </section>
      </div>
    </main>
  );
}
