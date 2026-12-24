import type { CSSProperties } from "react";
import type { TerrainData, TerrainMark } from "../../lib/terrain";
import { Glyph, type GlyphShape } from "./Glyph";
import { STATUS, type StatusKey } from "../../lib/status";

/** Zigzag between two points: the fault line of a disagreement (deterministic, no randomness). */
function fault(a: number[], b: number[]): string {
  const dx = b[0] - a[0], dy = b[1] - a[1], len = Math.hypot(dx, dy) || 1;
  const nx = -dy / len, ny = dx / len;
  const steps = Math.max(4, Math.min(14, Math.round(len / 14)));
  const pts = [`M${a[0]} ${a[1]}`];
  for (let i = 1; i < steps; i++) {
    const t = i / steps, s = i % 2 ? 5 : -5;
    pts.push(`L${(a[0] + dx * t + nx * s).toFixed(1)} ${(a[1] + dy * t + ny * s).toFixed(1)}`);
  }
  pts.push(`L${b[0]} ${b[1]}`);
  return pts.join("");
}

const WORD: Record<TerrainMark["kind"], string> = {
  open: "Open question", disagreement: "Disagreement", limit: "Recurring limit", bridge: "Method that might transfer",
};

/** A disagreement is drawn and worded by its STATUS (lib/status.ts), never by its kind: real = filled diamond,
 *  less sure or set aside = hollow diamond, not yet checked = dashed circle. Anything that is not known to be real or set aside
 *  counts as not yet checked. */
export function disagreementStatus(m: Pick<TerrainMark, "status">): "real" | "less-sure" | "set-aside" | "unchecked" {
  return m.status === "real" || m.status === "less-sure" || m.status === "set-aside" ? m.status : "unchecked";
}
const DIS_WORD = { real: STATUS.real.word, "less-sure": STATUS["less-sure"].word, "set-aside": "Set aside", unchecked: STATUS.unchecked.word } as const;
/** The words a mark is announced with: tooltip, aria-label and the plain list. */
export function markWord(m: TerrainMark): string {
  return m.kind === "disagreement" ? DIS_WORD[disagreementStatus(m)] : WORD[m.kind];
}
/** The shape of a mark in the plain list and the key: status decides for disagreements. */
export function markShape(m: TerrainMark): GlyphShape {
  if (m.kind === "disagreement") return STATUS[disagreementStatus(m) as StatusKey].shape;
  return { open: "circle", limit: "triangle", bridge: "bridge", disagreement: "diamond" }[m.kind] as GlyphShape;
}

function Mark({ m, featured }: { m: TerrainMark; featured: boolean }) {
  const [a, b] = [m.pts[0], m.pts[1]];
  const word = markWord(m), title = m.title_full ?? m.title;
  const label = title.startsWith(`${word}: `) ? title : `${word}: ${title}`;   // a flagged pair's own title already says its status
  const dis = m.kind === "disagreement" ? disagreementStatus(m) : null;
  let glyph;
  if (m.kind === "open") {
    glyph = (
      <g className={featured ? "flag featured" : "flag"} transform={`translate(${a[0]} ${a[1]})`}>
        <circle r={featured ? 7 : 5} fill="var(--flag)" stroke="var(--mark-edge)" strokeWidth="1.6" />
        {featured && <circle className="ping" r="7" fill="none" stroke="var(--flag)" strokeWidth="2" />}
      </g>
    );
  } else if (m.kind === "limit") {
    glyph = <path d="M0 -6.5 6.5 5 -6.5 5Z" transform={`translate(${a[0]} ${a[1]})`} fill="var(--ridge)" stroke="var(--mark-edge)" strokeWidth="1.5" strokeLinejoin="round" />;
  } else if (dis === "unchecked") {
    const b2 = b ?? a;
    // not yet checked by hand: two dashed circles joined by a dashed line (no fault zigzag)
    glyph = (
      <g>
        <path d={`M${a[0]} ${a[1]}L${b2[0]} ${b2[1]}`} fill="none" stroke="var(--ink)" strokeWidth="1.6" strokeDasharray="3 3" data-shape="dash-line" />
        {[a, b2].map((p, i) => (
          <circle key={i} cx={p[0]} cy={p[1]} r="6.5" fill="var(--paper)" stroke="var(--ink)" strokeWidth="1.8" strokeDasharray="3 3" data-shape="circle-dash" />
        ))}
      </g>
    );
  } else if (dis) {
    const real = dis === "real", b2 = b ?? a;
    glyph = (
      <g>
        <path d={fault(a, b2)} fill="none" stroke={real ? "var(--fault)" : "var(--muted)"} strokeWidth={real ? 2.4 : 1.4}
              strokeDasharray={real ? undefined : "3 3"} strokeLinejoin="round" />
        {[a, b2].map((p, i) => (
          <path key={i} d="M0 -6.5 6.5 0 0 6.5 -6.5 0Z" transform={`translate(${p[0]} ${p[1]})`} data-shape={real ? "diamond" : "diamond-open"}
                fill={real ? "var(--fault)" : "var(--paper)"} stroke={real ? "var(--mark-edge)" : "var(--ink)"}
                strokeWidth="1.5" strokeLinejoin="round" />
        ))}
      </g>
    );
  } else if (m.kind === "bridge" && b) {
    const mx = (a[0] + b[0]) / 2, my = Math.min(a[1], b[1]) - 26;
    glyph = (
      <g>
        <path d={`M${a[0]} ${a[1]}Q${mx} ${my} ${b[0]} ${b[1]}`} fill="none" stroke="var(--bridge)" strokeWidth="2" strokeDasharray="5 4" />
        {[a, b].map((p, i) => <circle key={i} cx={p[0]} cy={p[1]} r="4.5" fill="var(--bridge)" stroke="var(--mark-edge)" strokeWidth="1.5" />)}
      </g>
    );
  } else {
    glyph = <circle cx={a[0]} cy={a[1]} r="4" fill="var(--ink)" />;
  }
  // a not-yet-checked disagreement has its own class so the map's "Not yet checked" toggle can hide it on its own
  const cls = dis === "unchecked" ? "mark-unchecked" : dis === "less-sure" ? "mark-lesssure" : dis === "set-aside" ? "mark-setaside" : `mark-${m.kind}`;
  return <a href={m.href} aria-label={label} className={`mark ${cls}`} data-mark={m.id} data-status={dis ?? m.status}><title>{label}</title>{glyph}</a>;
}

/** Two one-point marks (open questions, limitations) of the same paper sit on the same spot, and the one drawn last
 *  covered the other completely: it could not be clicked. Each one that lands within a mark's width of an earlier one
 *  moves a little way round it, so every mark keeps a part of its own to click. Display only: the data is unchanged. */
function spread(marks: TerrainMark[]): TerrainMark[] {
  const one = (m: TerrainMark) => m.kind === "open" || m.kind === "limit";
  // the two-ended marks (bridges, disagreements) stay on their papers; their ends are the first spots taken
  const placed: [number, number][] = marks.filter((m) => !one(m)).flatMap((m) => m.pts.slice(0, 2) as [number, number][]);
  return marks.map((m) => {
    if (!one(m)) return m;
    let [x, y] = m.pts[0];
    for (let k = 0; k < 12 && placed.some(([px, py]) => Math.hypot(px - x, py - y) < 9); k++) {
      const ang = (k * 2.4) % (2 * Math.PI), rad = 11 + 3 * Math.floor(k / 6);    // golden-angle steps round the spot
      x = m.pts[0][0] + rad * Math.cos(ang); y = m.pts[0][1] + rad * Math.sin(ang);
    }
    placed.push([x, y]);
    return x === m.pts[0][0] && y === m.pts[0][1] ? m : { ...m, pts: [[x, y], ...m.pts.slice(1)] as TerrainMark["pts"] };
  });
}

/** Region names sit just above their area, unless a mark or another name is already there: then the nearest clear spot
 *  above or below. Widths are estimates (a phone draws the names larger, so names keep a phone's distance from each
 *  other). Display only, and the same every time. */
function placeRegions(regions: TerrainData["regions"], marks: TerrainMark[], [x0, y0, x1, y1]: number[]) {
  const spots = marks.flatMap((m) => m.pts.map((p) => [p[0], p[1]]));
  const done: { x: number; y: number; w: number }[] = [];
  return regions.map((r) => {
    const w = r.label.length * 7.6, wide = r.label.length * 11;
    const x = Math.min(Math.max(r.x, x0 + w / 2 + 6), x1 - w / 2 - 6);
    let best = { y: r.y - 18, cost: Infinity };
    for (const dy of [-18, -30, 24, -42, 36, -54, 48, -66, 60]) {
      const y = r.y + dy;
      if (y < y0 + 20 || y > y1 - 10) continue;
      const hit = spots.filter(([px, py]) => Math.abs(px - x) < w / 2 + 7 && py > y - 20 && py < y + 11).length;
      const clash = done.filter((d) => Math.abs(d.x - x) < (d.w + wide) / 2 && Math.abs(d.y - y) < 26).length;
      const cost = hit * 10 + clash * 40 + Math.abs(dy + 18) / 12;
      if (cost < best.cost) best = { y, cost };
    }
    done.push({ x, y: best.y, w: wide });
    return { label: r.label, x, y: best.y };
  });
}

/** The map: contours, one dot per paper, region labels, and every mark as a real link.
 *  Server-rendered SVG (no JavaScript needed to read it). `crop` frames the papers (library pages);
 *  the home page uses the whole field, which leans right so the headline sits on open ground. */
export default function Terrain({ data, featured, animate = false, crop = false, theme = "field", marks = true, labels = true, hits, thin = false, contoursId }: {
  data: TerrainData; featured?: string; animate?: boolean; crop?: boolean; theme?: "field" | "chart";
  marks?: boolean; labels?: boolean; hits?: string[];
  /** a lighter drawing for small tiles: every third contour level */
  thin?: boolean;
  /** gives the contour lines an id, so another drawing on the page can reuse them (<use>) */
  contoursId?: string;
}) {
  const [x0, y0, x1, y1] = crop ? data.bbox : [0, 0, data.W, data.H];
  const shown = spread(hits ? data.marks.filter((m) => hits.includes(m.id)) : data.marks);
  return (
    <svg className={`terrain terrain-${theme}${animate ? " animate" : ""}`} viewBox={`${x0} ${y0} ${x1 - x0} ${y1 - y0}`}
         preserveAspectRatio="xMidYMid meet" role={marks && shown.length > 0 ? "group" : "img"}
         aria-label={`Map of ${data.n} papers. Nearby papers describe similar work.`}>
      <g className="contours" fill="none" id={contoursId}>
        {data.contours.filter((c) => !thin || c.level % 3 === 1).map((c, i) => (
          <path key={i} d={c.d} pathLength={1} className="draw"
                style={{ "--lv": c.level, animationDelay: `${c.level * 0.05}s`, strokeOpacity: 0.16 + 0.07 * c.level,
                         strokeWidth: 0.7 + 0.12 * c.level } as CSSProperties} />
        ))}
      </g>
      <g className="papers" aria-hidden="true"><path d={data.papers.map(([, x, y]) => `M${x} ${y}h.1`).join("")} /></g>
      {labels && <g className="regions" aria-hidden="true">{placeRegions(data.regions, marks ? shown : [], [x0, y0, x1, y1]).map((r) => <text key={r.label} x={r.x} y={r.y}>{r.label}</text>)}</g>}
      {hits && hits.length > 0 && (
        <g className="rings" aria-hidden="true">
          {shown.map((m) => <circle key={m.id} cx={m.pts[0][0]} cy={m.pts[0][1]} r="26" />)}
        </g>
      )}
      {marks && <g className="marks">{shown.map((m) => <Mark key={m.id} m={m} featured={m.id === featured} />)}</g>}
    </svg>
  );
}

/** The same marks as a plain list, for screen readers, phones and keyboards. Each row is linked to its mark on the map
 *  (hover and focus highlight both; see MapExplorer). */
export function MarkList({ data, limit = 12 }: { data: TerrainData; limit?: number }) {
  const waiting = (m: TerrainMark) => m.status === "unchecked" || m.status === "less-sure" || m.status === "set-aside";
  const rows = [...data.marks.filter((m) => !waiting(m)).slice(0, limit), ...data.marks.filter(waiting).slice(0, limit)];
  return (
    <ul className="mark-list">
      {rows.map((m) => (
        <li key={m.id} data-mark={m.id} data-status={m.status}>
          <a href={m.href} data-mark={m.id} title={m.title_full}><Glyph shape={markShape(m)} /><span><span className="sr-only">{markWord(m)}: </span>{m.title}</span></a>
        </li>
      ))}
    </ul>
  );
}
