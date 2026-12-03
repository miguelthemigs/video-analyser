// Small formatting helpers. Every time on screen is derived from a frame number and the frame rate.

export const modelName = (m?: string | null) =>
  !m ? "–" : m.includes("opus") ? "Opus" : m.includes("sonnet") ? "Sonnet" : m.includes("haiku") ? "Haiku" : m;

export const archName = (a?: string | null) => (a === "b" ? "one call per shot" : "one call, all shots");

const pad = (n: number) => String(n).padStart(2, "0");

/** 00:24 */
export function clock(s: number) {
  const t = Math.max(0, Math.floor(s));
  return `${pad(Math.floor(t / 60))}:${pad(t % 60)}`;
}

/** 00:06.00 */
export function clockFine(s: number) {
  const t = Math.max(0, s);
  const whole = Math.floor(t);
  return `${pad(Math.floor(whole / 60))}:${pad(whole % 60)}.${pad(Math.floor((t - whole) * 100))}`;
}

/** 00:06.4 (for shot times: short shots need the tenths) */
export function clockTenth(s: number) {
  const t = Math.max(0, Math.floor(s * 10) / 10);
  const whole = Math.floor(t);
  return `${pad(Math.floor(whole / 60))}:${pad(whole % 60)}.${Math.round((t - whole) * 10) % 10}`;
}

/** "25/1" -> 25 */
export function fps(rate: string) {
  const [n, d] = rate.split("/").map(Number);
  return d ? n / d : n;
}

export const money = (x?: number | null) => (x == null ? "–" : `$${x.toFixed(2)}`);

/** 18402 -> "18 402" (thin grouping, as on the console) */
export const thousands = (n: number) => String(Math.round(n)).replace(/\B(?=(\d{3})+(?!\d))/g, " ");

/** [1,2,3,5] -> "1–3, 5" */
export function ranges(ids: number[]) {
  const s = [...ids].sort((a, b) => a - b);
  const out: string[] = [];
  for (let i = 0; i < s.length; ) {
    let j = i;
    while (j + 1 < s.length && s[j + 1] === s[j] + 1) j++;
    out.push(j > i ? `${s[i]}–${s[j]}` : `${s[i]}`);
    i = j + 1;
  }
  return out.join(", ");
}

export const shotsLabel = (ids: number[]) => (ids.length === 0 ? "–" : `${ids.length > 1 ? "shots" : "shot"} ${ranges(ids)}`);

export function started(iso?: string | null) {
  if (!iso) return "–";
  const d = new Date(iso);
  const mon = d.toLocaleString("en-GB", { month: "short" });
  return `${d.getDate()} ${mon} ${pad(d.getHours())}:${pad(d.getMinutes())}`;
}
