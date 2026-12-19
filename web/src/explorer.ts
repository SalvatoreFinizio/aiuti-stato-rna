// The control graph of public companies. The State is at the centre, the ministries form the inner ring,
// and each group opens outwards in its own sector: the same picture at every visit, not a random tangle.
// Data: the JSON block written by scripts/sitegen/pages/esploratore.py. No React: d3 draws, HTML lists.
import { drag } from "d3-drag";
import { select } from "d3-selection";
import "d3-transition";
import { zoom, zoomIdentity, type ZoomTransform } from "d3-zoom";
import "./explorer.css";

type Link = { s: number; t: number; k: "g" | "d" | "i"; q: number | null; x: string; from: Node; to: Node };
type Node = {
  // from the data: name, shorter name for the graph, acronym for a narrow one, official name, level, group in the list, kind (State, ministry, company), branch, aid (€ bn), awards, region, ATECO
  id: string; l: string; t?: string; u?: string; f?: string; v: number; g: number; k: 0 | 1 | 2; b: string; e?: number; n?: number; r?: string; c?: string; h?: string;                       // h: colour of the group
  up: Link[]; down: Link[]; root?: Node; kids: Node[];
  a: number; arc?: [number, number]; hx: number; hy: number;           // home: angle, stretch of ring (ministries), position
  x: number; y: number; tx: number; ty: number;                        // where it is, where it is going
  d: number; w: number; side: number;                                  // radius and label width on screen, side the label is on
  wu: number; cut: boolean;                                            // width of the acronym, and whether it stands for the name
};
type Box = [x0: number, y0: number, x1: number, y1: number];

const EN = document.documentElement.lang === "en";
const REDUCED = matchMedia("(prefers-reduced-motion: reduce)").matches;
const NARROW = matchMedia("(max-width: 899px)");                        // one column: see explorer.css
const tr = (it: string, en: string) => (EN ? en : it);
const num = (n: number, d = 0) => n.toLocaleString(EN ? "en-GB" : "it-IT", { minimumFractionDigits: d, maximumFractionDigits: d, useGrouping: "always" as never });
const esc = (s: string) => s.replace(/&/g, "&amp;").replace(/</g, "&lt;");
const plain = (s: string) => s.normalize("NFD").replace(/\p{M}/gu, "").replace(/[’']/g, " ").toLowerCase();
const $ = <T extends HTMLElement>(id: string) => document.getElementById(id) as T;

/** Aid in words: the data has four decimals of a billion, so anything under €50,000 reads as zero. */
function money(n: Node) {
  if (!n.n) return tr("nessun aiuto", "no aid");
  const e = n.e!;
  if (!e) return tr("meno di 50 mila €", "under €50,000");
  return e >= 1 ? tr(`${num(e, 2)} mld`, `€${num(e, 2)}bn`) : tr(`${num(e * 1000, 1)} mln`, `€${num(e * 1000, 1)}m`);
}

// ── layout, in pixels of the starting view on a large screen ────────────────
const TURN = 2 * Math.PI;
const RING = NARROW.matches ? 94 : 62;        // ministries: wider on a small screen, so that the name of the State fits inside
const TICK = 0.15;               // angle of a small ministry on the ring
const FIRST = 190;               // heads of the large groups
const SMALL = 204;               // heads of the small ones
const SOLO = 316;                // companies without subsidiaries
const SUB = 280;                 // holdings with subsidiaries of their own
const OUT = [338, 368];          // outer ring: without aid, with aid
const DEEP = 22;                 // third level, a little further out
const EXTENT = 416;              // radius that must stay visible
const LINE = 13;                 // height of a stacked label
// Neighbours in the crown share a subsidiary or a shareholder, which keeps the cross links short.
const CROWN = ["LEONARDO", "AGENZIA ATTR INVEST INVITALIA", "CDP", "POSTE ITALIANE", "ENI"];
const BASE = ["BANCA MONTE DEI PASCHI DI SIENA", "ENEL", "FERROVIE DELLO STATO ITALIANE"];

const disc = (e: number) => 8.7 * Math.sqrt(e);                         // area proportional to aid
const size = (n: Node) => (n.k === 0 ? 7 : n.k === 1 ? 4 : Math.max(3, disc(n.e ?? 0)));
const hue = (n: Node) => (n.h ? `var(--${n.h})` : null);
const big = (n: Node) => (n.e ?? 0) >= 0.5;                             // amount written on the graph
const polar = (r: number, a: number): [number, number] => [r * Math.cos(a), r * Math.sin(a)];
const sum = (xs: number[]) => xs.reduce((a, b) => a + b, 0);
/** The angle itself if it lies on the arc, else the nearer end. */
const onArc = ([p, q]: [number, number], a: number) => {
  const t = p + ((((a - p) % TURN) + TURN) % TURN);
  return t <= q ? t : t - q < p + TURN - t ? q : p;
};

/** Order inside a fan: recipients spread evenly among the others, the largest in the middle. */
function spread(ns: Node[]) {
  const aided = ns.filter((n) => n.n).sort((a, b) => b.e! - a.e! || b.n! - a.n!);
  const none = ns.filter((n) => !n.n).sort((a, b) => a.l.localeCompare(b.l));
  const mid: Node[] = [];
  aided.forEach((n, i) => (i % 2 ? mid.push(n) : mid.unshift(n)));
  const out: Node[] = new Array(ns.length);
  mid.forEach((n, i) => { out[Math.floor(((i + 0.5) * ns.length) / mid.length)] = n; });
  for (let i = 0; i < out.length; i++) out[i] ??= none.shift()!;
  return out;
}

/** Gives every node its home. */
function place(nodes: Node[]) {
  const first = nodes.filter((n) => n.k === 2 && n.v === 1);
  const heads = new Map(first.filter((n) => n.kids.length).map((n) => [n.b, n]));
  const pick = (ids: string[]) => ids.map((b) => heads.get(b)!).filter(Boolean);
  const crown = pick(CROWN), base = pick(BASE);
  const small = [...heads.values()].filter((n) => !crown.includes(n) && !base.includes(n)).sort((a, b) => a.kids.length - b.kids.length || b.l.localeCompare(a.l));
  const other = (n: Node) => Number(n.root!.id !== "MEF");
  const solo = first.filter((n) => !n.kids.length).sort((a, b) => other(a) - other(b) || a.root!.id.localeCompare(b.root!.id) || (b.e ?? -1) - (a.e ?? -1) || (b.n ?? 0) - (a.n ?? 0) || a.l.localeCompare(b.l));

  const leaves = (n: Node): Node[] => (n.kids.length ? n.kids.flatMap(leaves) : [n]);
  const aid = (n: Node) => sum(leaves(n).map((m) => m.e ?? 0));
  for (const h of heads.values()) {
    const subs = h.kids.filter((n) => n.kids.length).sort((a, b) => b.kids.length - a.kids.length || aid(b) - aid(a));
    for (const s of subs) s.kids = spread(s.kids);
    // a subsidiary shared with another group sits on that side
    const shared = (n: Node) => { const l = n.up.find((l) => l.from !== n.root); return l ? Math.sign(CROWN.indexOf(l.from.b) - CROWN.indexOf(h.b)) : 0; };
    const rest = h.kids.filter((n) => !n.kids.length), own = spread(rest.filter((n) => !shared(n)));
    const half = subs.length === 1 ? Math.floor(own.length / 2) : 0;
    h.kids = [...rest.filter((n) => shared(n) < 0), ...own.slice(0, half), ...subs, ...own.slice(half), ...rest.filter((n) => shared(n) > 0)];
  }

  const slot = (n: Node) => Math.max(8, 2 * size(n) + 5);
  const wide = (h: Node) => sum(leaves(h).map(slot)) * (h.id === "CDP" ? 1.3 : 1);       // three generations need more air
  const fan = (h: Node, a0: number, width: number, r: number) => {
    const k = width / sum(leaves(h).map(slot));
    let a = a0;
    for (const n of leaves(h)) { n.a = a + (slot(n) * k) / 2; a += slot(n) * k; }
    const centre = (n: Node) => { if (n.kids.length) { const ls = leaves(n); n.kids.forEach(centre); n.a = (ls[0].a + ls.at(-1)!.a) / 2; } };
    centre(h);
    const put = (n: Node, r: number) => { [n.hx, n.hy] = polar(r, n.a); };
    put(h, r);
    for (const n of h.kids) {
      put(n, n.kids.length ? SUB : OUT[n.n ? 1 : 0]);
      for (const m of n.kids) put(m, OUT[m.n ? 1 : 0] + DEEP);
    }
  };

  const rim = OUT[1], gap = 14 / rim, stack = 2.2;                      // stack: the two sides, where names are listed
  const f = (TURN - stack - gap * (crown.length + base.length + 2)) / (sum([...crown, ...base].map(wide)) / rim);
  const widths = (hs: Node[]) => hs.map((h) => (wide(h) * f) / rim);
  const open = -Math.PI / 2 - (sum(widths(crown)) + gap * (crown.length - 1)) / 2;
  let a = open;
  widths(crown).forEach((w, i) => { fan(crown[i], a, w, FIRST); a += w + gap; });
  // the right side ends where Enel falls exactly under the State
  const ws = widths(base), axis = base.findIndex((h) => h.id === "ENEL");
  const end = axis < 0 ? a + stack / 2 : Math.PI / 2 - ws[axis] / 2 - sum(ws.slice(0, axis).map((w) => w + gap)) - gap;
  const y0 = SOLO * Math.sin(a), y1 = SOLO * Math.sin(end), need = solo.map((n) => Math.max(LINE, 2 * size(n) + 3));
  let y = y0;
  solo.forEach((n, i) => { const h = (need[i] / sum(need)) * (y1 - y0); n.a = Math.asin((y + h / 2) / SOLO); [n.hx, n.hy] = polar(SOLO, n.a); y += h; });
  a = end + gap;
  ws.forEach((w, i) => { fan(base[i], a, w, FIRST); a += w + gap; });
  // the left side: small groups, the largest at the top
  const room = open + TURN - gap - a;
  let each = small.map((h) => h.kids.length + 1);
  for (let turn = 0; turn < 4; turn++) {                                 // a steeper position needs a wider angle for the same line height
    const u = room / sum(each);
    let b = a;
    each = small.map((h, i) => { const c = b + (each[i] * u) / 2; b += each[i] * u; return Math.max((h.kids.length * 9 + 9) / rim, LINE / SMALL / Math.abs(Math.cos(c))); });
  }
  const u = room / sum(each);
  small.forEach((h, i) => { fan(h, a, each[i] * u - 9 / rim, SMALL); a += each[i] * u; });

  // the ring: the MEF takes all of it but the stretch facing the holdings of the other ministries
  const mef = nodes.find((n) => n.id === "MEF")!;
  const rest = nodes.filter((n) => n.k === 1 && n !== mef).sort((p, q) => p.kids[0].a - q.kids[0].a);
  const held = rest.flatMap((m) => m.kids.map((n) => n.a)), mid = sum(held) / held.length;
  rest.forEach((m, i) => { m.a = mid + (i - (rest.length - 1) / 2) * TICK; m.arc = [m.a - TICK * 0.32, m.a + TICK * 0.32]; });
  mef.a = -Math.PI / 2;
  mef.arc = [rest.at(-1)!.a + TICK * 0.68, rest[0].a - TICK * 0.68 + TURN];
  for (const m of [mef, ...rest]) [m.hx, m.hy] = polar(RING, m.a);
}

// ── the page ────────────────────────────────────────────────────────────────
function start(box: HTMLElement) {
  const { nodes, links } = JSON.parse($("xp-data").textContent!) as { nodes: Node[]; links: Link[] };
  for (const n of nodes) Object.assign(n, { up: [], down: [], kids: [], a: 0, hx: 0, hy: 0, w: 0, side: -1 });
  for (const l of links) { l.from = nodes[l.s]; l.to = nodes[l.t]; l.from.down.push(l); l.to.up.push(l); }
  for (const n of nodes) {
    n.root = (n.up.find((l) => l.from.b === n.b) ?? n.up.find((l) => l.from.k < 2))?.from;
    n.root?.kids.push(n);
  }
  place(nodes);
  for (const n of nodes) { n.x = n.tx = n.hx; n.y = n.ty = n.hy; }
  const mef = nodes.find((n) => n.id === "MEF")!;
  const head = (n: Node) => n.k === 2 && n.v === 1 && n.kids.length > 0;
  const major = (n: Node) => big(n) || (head(n) && n.kids.length >= 10);

  // drawing
  const svg = select(box).append("svg").attr("class", "xp-svg").attr("role", "img")
    .attr("aria-label", tr(`Grafo di ${nodes.length} entità e ${links.length} legami. Le stesse società si raggiungono dalla ricerca e dall’elenco dei gruppi.`, `Graph of ${nodes.length} entities and ${links.length} links. The same companies can be reached from the search and the list of groups.`));
  const scene = svg.append("g");
  const edges = scene.append("g").selectAll<SVGLineElement, Link>("line").data(links).join("line").attr("class", (l) => `xp-l ${l.k}${l.q != null && l.q < 50 ? " m" : ""}`).style("--c", (l) => hue(l.to));
  const ring = scene.append("g").selectAll<SVGPathElement, Node>("path").data(nodes.filter((n) => n.arc)).join("path").attr("class", "xp-ring");
  const dots = scene.append("g").selectAll<SVGCircleElement, Node>("circle").data(nodes.filter((n) => !n.arc)).join("circle").attr("class", (n) => `xp-n${n.n || !n.k ? " on" : ""}${n.k ? "" : " st"}`).style("--c", hue);
  const names = scene.append("g").selectAll<SVGTextElement, Node>("text").data(nodes).join("text").attr("class", (n) => `xp-t${major(n) || !n.k ? " b" : head(n) ? " b s" : n.n || n.k === 1 ? " on" : ""}`);
  const tip = select(box).append("div").attr("class", "xp-tip tip").attr("hidden", "").on("click", () => choose(null)).node()!;

  let W = 0, H = 0, s0 = 1, T: ZoomTransform = zoomIdentity, drawn = 0, busy = false;
  let group = -1, peek = -1, hits: Set<Node> | null = null, only = false, sel: Node | null = null, over: Node | Link | null = null;

  // what is in focus: nodes and links kept dark while the rest fades
  type Focus = { nodes: Set<Node>; links: Set<Link> };
  const climb = (n: Node, f: Focus) => { f.nodes.add(n); for (const l of n.up) { f.links.add(l); climb(l.from, f); } return f; };
  const descend = (n: Node, f: Focus) => { for (const l of n.down) { f.links.add(l); f.nodes.add(l.to); if (n.k === 2 && l.to.root === n) descend(l.to, f); } };
  const family = (n: Node, f: Focus) => { climb(n, f); descend(n, f); return f; };
  const focus = (): Focus | null => {
    const f: Focus = { nodes: new Set(), links: new Set() }, g = peek >= 0 ? peek : group;
    if (hits) for (const n of hits) f.nodes.add(n);
    else if (g >= 0) for (const n of nodes) if (n.g === g) climb(n, f);
    if (sel && peek < 0) family(sel, f);
    return hits || g >= 0 || sel ? f : null;
  };
  // "recipients only" keeps the holdings on the way to a recipient, so no chain is broken
  const bridge = new Set<Node>();
  for (const n of nodes) if (n.n) climb(n, { nodes: bridge, links: new Set() });
  const shown = (n: Node) => !only || bridge.has(n);

  let lit: Focus | null = null;
  function paint() {
    lit = focus();
    const near = over && "id" in over && over.k ? family(over, { nodes: new Set(), links: new Set() }) : null;
    const cls = (s: typeof dots | typeof ring) => (s as typeof dots).classed("off", (n) => !!lit && !lit.nodes.has(n)).classed("hi", (n) => !!lit?.nodes.has(n) || n === over).classed("gone", (n) => !shown(n));
    cls(dots); cls(ring);
    dots.classed("sel", (n) => n === sel || n === over);
    edges.classed("off", (l) => !!lit && !lit.links.has(l) && !near?.links.has(l)).classed("hi", (l) => !!lit?.links.has(l) || !!near?.links.has(l) || l === over).classed("gone", (l) => !shown(l.to));
    write();
    note();
  }

  function draw() {
    const k = T.k;
    scene.attr("transform", `translate(${T.x},${T.y})`);
    if (k !== drawn) {
      drawn = k;
      for (const n of nodes) n.d = Math.max(n.k ? 2 : 4, size(n) * s0);
      dots.attr("transform", (n) => `translate(${n.x * k},${n.y * k})`).attr("r", (n) => n.d);
      ring.attr("d", (n) => { const [p, q] = n.arc!, r = RING * k; return `M${polar(r, p)}A${r},${r} 0 ${q - p > Math.PI ? 1 : 0} 1 ${polar(r, q)}`; });
      edges.each(function (l) {
        const [x, y] = from(l);
        for (const [a, v] of [["x1", x], ["y1", y], ["x2", l.to.x], ["y2", l.to.y]] as const) this.setAttribute(a, (v * k).toFixed(1));
      });
      write();
    }
    note();
  }
  /** Links of the MEF leave its ring at the point that faces the company. */
  const from = (l: Link): [number, number] => (l.from === mef ? polar(RING, onArc(mef.arc!, Math.atan2(l.to.y, l.to.x))) : [l.from.x, l.from.y]);

  // ── names: only where they fit, so more of them appear while zooming in ──
  const rank = (n: Node) => (!n.k ? 1e6 : n === mef ? 1e5 : big(n) ? 1e4 + n.e! : head(n) ? 1e3 + n.kids.length : n.k === 1 ? 600 : n.v === 1 ? 500 : n.kids.length ? 400 : n.n ? 100 + n.e! : 0);
  const order = [...nodes].sort((a, b) => rank(b) - rank(a));
  const cuts = (l: Link, b: Box) => {                                  // does the link pass through the box?
    const [fx, fy] = from(l), x = fx * T.k, y = fy * T.k, dx = l.to.x * T.k - x, dy = l.to.y * T.k - y;
    let p = 0, q = 1;
    for (const [d, lo, hi] of [[dx, b[0] - x, b[2] - x], [dy, b[1] - y, b[3] - y]]) {
      if (Math.abs(d) < 1e-6) { if (lo > 0 || hi < 0) return false; continue; }
      p = Math.max(p, Math.min(lo / d, hi / d)); q = Math.min(q, Math.max(lo / d, hi / d));
    }
    return p < q;
  };
  let wide: boolean | null = null;
  function letter() {                                                    // texts and their widths
    if (wide === (wide = !NARROW.matches)) return;
    names.text((n) => n.u ?? "").each(function (n) { n.wu = n.u ? this.getComputedTextLength() : 0; n.cut = !wide && !!n.u; });
    names.text((n) => (wide ? n.t : n.u ?? n.t) ?? n.l).filter(big).append("tspan").attr("dx", 5).text((n) => num(n.e!, 1));
    names.each(function (n) { n.w = this.getComputedTextLength(); });
  }
  function write() {
    const k = T.k, rest = k < s0 * 1.02, taken: Box[] = [[W - 60 - T.x, H - 98 - T.y, W - T.x, H - T.y]],      // the zoom buttons
       spot = new Map<Node, [number, number, string]>();
    const live = nodes.filter((n) => shown(n) && (!lit || lit.nodes.has(n)) && !n.arc), roads = links.filter((l) => shown(l.to) && (!lit || lit.links.has(l)));
    const inside = (x0: number, y0: number, x1: number, y1: number) => busy || (x0 + T.x > 4 && x1 + T.x < W - 4 && y0 + T.y > 4 && y1 + T.y < H - 4);      // at rest no name is cut by the edge
    for (const n of order) {
      if (!shown(n) || (lit && !lit.nodes.has(n)) || !inside(n.x * k, n.y * k, n.x * k, n.y * k) || (n.k === 1 && n !== mef && k < s0 * 2.4)) continue;
      if (!lit && k < 0.75 && n.k === 2 && !major(n) && (n.e ?? 0) < 0.01) continue;      // on a phone only names above €10m, until zoomed
      const x = n.x * k, y = n.y * k, g = n.d + (n.arc ? 10 : 5), c = Math.cos(n.a), up = Math.sin(n.a) < 0;
      const at: [number, number, string][] = [
        [x + g, y + 4.5, "start"], [x - g, y + 4.5, "end"], [x, y - g - 1, "middle"], [x, y + g + 10, "middle"],
        [x - n.d, y - g - 1, "start"], [x + n.d, y - g - 1, "end"], [x - n.d, y + g + 10, "start"], [x + n.d, y + g + 10, "end"], [x, y + 4.5, "middle"], [x - g, y - 4, "end"], [x + g, y - 4, "start"]];
      const sides = c >= 0 ? [0, 1] : [1, 0], out = up ? [2, 4, 5] : [3, 6, 7];
      const lean = c >= 0 ? [5, 7, 9] : [4, 6, 10];                       // above or below, leaning inwards
      const tries = n === mef ? [8] : !n.k ? [1] : head(n) ? [...sides, up ? 3 : 2, up ? 2 : 3] : Math.abs(c) > 0.3 ? [sides[0], ...out, ...(big(n) ? [...lean, sides[1]] : [])] : big(n) ? [...sides, ...out] : [...out, ...sides];
      if (n.side >= 0 && (lit || !rest)) tries.unshift(n.side);            // no hopping from side to side while exploring
      const hi = major(n) ? 10.5 : 9.5, lo = major(n) ? 3 : 2.5;
      let best = -1, least = major(n) || head(n) ? 99 : n.kids.length ? 2 : Math.floor((k / s0 - 1) * 1.5), found: Box | null = null;
      // a large group whose name does not fit anywhere shows its acronym
      for (const w of wide && n.u ? [n.w, n.wu] : [n.w]) {
      if (best >= 0) break;
      n.cut = w !== n.w || (!wide && !!n.u);
      for (const i of tries) {
        const [tx, ty, anchor] = at[i], x0 = anchor === "start" ? tx : anchor === "end" ? tx - w : tx - w / 2;
        const b: Box = [x0 - 2, ty - hi, x0 + w + 2, ty + lo];
        if (!inside(...b)) continue;
        if (taken.some((o) => b[0] < o[2] && b[2] > o[0] && b[1] < o[3] && b[3] > o[1])) continue;
        if (live.some((m) => m !== n && m.x * k + m.d > b[0] && m.x * k - m.d < b[2] && m.y * k + m.d > b[1] - 1 && m.y * k - m.d < b[3] + 1)) continue;
        const cost = n === mef || !n.k ? 0 : sum(roads.filter((l) => (l.from !== n || head(n)) && cuts(l, b)).map((l) => (l.to !== n ? 1 : head(n) ? 0.4 : 1.5)));
        if (cost < least || (best < 0 && cost === least)) { best = i; least = cost; found = b; }
        if (!cost || tries[0] === n.side || (head(n) && !major(n))) break;      // small heads keep to one column
      }
      }
      if (best >= 0) { taken.push(found!); spot.set(n, at[best]); n.side = best; }
    }
    names.each(function (n) {
      const t = spot.get(n);
      this.classList.toggle("show", !!t);
      if (n.u && this.firstChild) this.firstChild.nodeValue = n.cut ? n.u : n.t ?? n.l;
      if (t) { this.setAttribute("x", t[0].toFixed(1)); this.setAttribute("y", t[1].toFixed(1)); this.setAttribute("text-anchor", t[2]); }
    });
  }

  // ── details of a node or a link ──
  const level = ["", tr("primo", "first"), tr("secondo", "second"), tr("terzo", "third")];
  const pct = (q: number | null) => (q === null ? tr("quota n.d.", "stake n/a") : `${num(q, Number.isInteger(q) ? 0 : 2)}%`);
  function card(o: Node | Link) {
    const row = (a: string, b?: string) => (b ? `<div><dt>${a}</dt><dd>${b}</dd></div>` : "");
    const who = (n: Node) => esc(n.k === 1 && n !== mef ? n.f! : n.l);
    if (!("id" in o)) {
      const share = o.q === null ? "" : `, ${o.q < 50 ? tr("di minoranza", "minority") : o.q > 50 || /più un’azione|plus one share/.test(o.x) ? tr("di maggioranza", "majority") : tr("paritetica", "equal")}`;
      return `<div class="tip-h"><b>${who(o.to)}</b></div><div class="tip-v">${pct(o.q)}</div><dl>${row(tr("Azionista", "Held by"), who(o.from))}${row(tr("Quota", "Stake"), `${o.k === "d" ? tr("diretta", "direct") : tr("indiretta", "indirect")}${share}`)}</dl>${o.x ? `<p>${o.x}</p>` : ""}`;
    }
    const kids = o.down.length;
    if (o.k < 2) return `<div class="tip-h"><b>${o.k ? who(o) : esc(o.l)}</b></div><div>${o.k && o !== mef ? "" : esc(o.f!)}</div>${o.k ? `<div>${kids} ${kids > 1 ? tr("quote dirette", "direct stakes") : tr("quota diretta", "direct stake")}</div>` : ""}`;
    const held = o.up.map((l) => `${who(l.from)}\u00a0${pct(l.q)}`).join(", "), notes = o.up.map((l) => l.x).filter(Boolean);
    return `<div class="tip-h"><b>${esc(o.l)}</b></div>${o.f ? `<div class="f">${esc(o.f)}</div>` : ""}`
      + (o.n ? `<div class="tip-v">${money(o)}</div><div class="n">${num(o.n)} ${o.n > 1 ? tr("concessioni", "awards") : tr("concessione", "award")}</div>` : `<div class="n">${tr("Nessun aiuto trovato nel registro", "No aid found in the register")}</div>`)
      + `<dl>${row(tr("Livello", "Level"), level[o.v])}${row(o.up.length > 1 ? tr("Azionisti", "Held by") : tr("Azionista", "Held by"), held)}${row("ATECO", o.c && `${o.c}, ${tr("da un aiuto recente", "from a recent award")}`)}`
      + `${row(tr("Regione", "Region"), o.r)}${row(tr("Partecipate", "Holdings"), kids ? num(kids) : "")}</dl>${notes.map((x) => `<p>${x}</p>`).join("")}`;
  }
  let shownCard: Node | Link | null = null, spotX = 0, spotY = 0;
  function note() {
    const o = over ?? sel;
    tip.toggleAttribute("hidden", !o);
    names.classed("mute", (n) => n === o);
    if (!o) { shownCard = null; return; }
    if (o !== shownCard) { tip.innerHTML = card(o); shownCard = o; }
    if (NARROW.matches) { tip.style.transform = ""; return; }
    const w = tip.offsetWidth, h = tip.offsetHeight, node = "id" in o;
    const x = node ? o.x * T.k + T.x : spotX, y = node ? o.y * T.k + T.y : spotY, g = (node ? o.d : 0) + 14;
    // a head opens outwards, so its card goes on the inner side; a leaf has free space outside
    const right = node && (o.kids.length ? o.x < 0 : o.x >= 0) || !node;
    const px = right ? (x + g + w > W - 8 ? x - g - w : x + g) : x - g - w < 8 ? x + g : x - g - w;
    tip.style.transform = `translate(${Math.round(Math.max(8, Math.min(px, W - w - 8)))}px,${Math.round(Math.max(8, Math.min(y - 28, H - h - 8)))}px)`;
  }

  // ── camera ──
  const cam = zoom<SVGSVGElement, unknown>().clickDistance(4).translateExtent([[-820, -660], [820, 660]])
    .filter((ev) => (ev.type === "wheel" ? !NARROW.matches || ev.ctrlKey : ev.touches ? ev.touches.length > 1 || !NARROW.matches : !ev.ctrlKey && !ev.button))
    .on("start", () => { busy = true; })
    .on("zoom", (ev) => { T = ev.transform; draw(); })
    .on("end", () => { busy = false; write(); });
  const home = () => zoomIdentity.translate(W / 2, H / 2).scale(s0);
  const go = (t: ZoomTransform, still = REDUCED) => cam.transform((still ? svg : (svg as any).transition().duration(600).ease((u: number) => 1 - (1 - u) ** 4)) as never, t);
  const view = (x: number, y: number, k: number) => zoomIdentity.translate(W / 2, (H - (NARROW.matches ? tip.offsetHeight : 0)) / 2).scale(k).translate(-x, -y);
  /** The largest scale at which these companies and their names, which hang outwards, fit the window. */
  function frame(ns: Node[]) {
    const most = NARROW.matches ? 120 : 999, pad = NARROW.matches ? 12 : 32;
    for (let k = s0 * 4; ; k *= 0.97) {
      const b: Box = [1e9, 1e9, -1e9, -1e9];
      for (const n of ns) {
        const c = Math.cos(n.a), w = Math.min(n.w, most) + 12, [l, r] = !n.k ? [w, 8] : Math.abs(c) < 0.3 ? [w / 2, w / 2] : c > 0 === !head(n) ? [n.d, n.d + w] : [n.d + w, n.d];
        b[0] = Math.min(b[0], n.x * k - l); b[2] = Math.max(b[2], n.x * k + r);
        b[1] = Math.min(b[1], n.y * k - n.d - 16); b[3] = Math.max(b[3], n.y * k + n.d + 16);
      }
      if (k > s0 && (b[2] - b[0] > W - 2 * pad || b[3] - b[1] > H - 2 * pad)) continue;
      return go(zoomIdentity.translate((W - b[0] - b[2]) / 2, (H - b[1] - b[3]) / 2).scale(k));
    }
  }
  function resize() {
    letter();
    const still = !W || Math.abs(T.k - s0) < 1e-6;
    W = box.clientWidth; H = box.clientHeight;
    s0 = Math.min((H - (NARROW.matches ? 16 : 32)) / 2 / EXTENT, (W / 2 - (NARROW.matches ? 8 : 130)) / (NARROW.matches ? 392 : OUT[1]));
    cam.scaleExtent([s0 * 0.8, s0 * 9]);
    drawn = 0;
    if (still) go(home(), true); else draw();
    key();
  }
  function key() {                                                       // size legend, on the scale of the graph
    const R = disc(10) * s0, w = 2 * R;
    $("xp-size").innerHTML = `<svg width="${w + 58}" height="${w + 9}" aria-hidden="true">${[10, 1].map((v) => {
      const r = disc(v) * s0, y = w + 8 - 2 * r;
      return `<circle cx="${R + 1}" cy="${y + r}" r="${r}"/><line x1="${R + 1}" x2="${w + 10}" y1="${y}" y2="${y}"/><text x="${w + 14}" y="${y + 4.5}">${EN ? `€${v}bn` : `${v} mld`}</text>`;
    }).join("")}</svg>`;
  }

  // ── pointer ──
  function hit(ev: MouseEvent | Touch, reach = 9): Node | Link | null {
    const r = box.getBoundingClientRect(), x = ev.clientX - r.left - T.x, y = ev.clientY - r.top - T.y, k = T.k;
    let best: Node | null = null, d = reach;
    for (const n of nodes) {
      if (!shown(n)) continue;
      const a = n.arc ? onArc(n.arc, Math.atan2(y, x)) : 0, [nx, ny] = n.arc ? polar(RING * k, a) : [n.x * k, n.y * k];
      const m = Math.hypot(x - nx, y - ny) - (n.arc ? 0 : n.d) + (lit && !lit.nodes.has(n) ? 4 : 0);
      if (m < d) { d = m; best = n; }
    }
    if (best || reach > 9) return best;
    let near: Link | null = null, e = 4;
    for (const l of links) {
      if (l.k === "g" || !shown(l.to) || (lit && !lit.links.has(l))) continue;
      const [ax, ay] = from(l).map((v) => v * k), dx = l.to.x * k - ax, dy = l.to.y * k - ay;
      const t = Math.max(0, Math.min(1, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy || 1))), m = Math.hypot(x - ax - t * dx, y - ay - t * dy);
      if (m < e) { e = m; near = l; }
    }
    return near;
  }
  const hover = (o: Node | Link | null) => { if (o !== over) { over = o; svg.classed("point", !!o && "id" in o); paint(); } };
  svg.on("pointermove", (ev: PointerEvent) => {
    if (ev.pointerType === "touch" || ev.buttons) return;
    const r = box.getBoundingClientRect();
    spotX = ev.clientX - r.left; spotY = ev.clientY - r.top;
    const o = hit(ev);
    if (o && o === over && !("id" in o)) note(); else hover(o);
  }).on("pointerleave", () => hover(null));
  svg.on("click", (ev: MouseEvent) => {
    const o = hit(ev, NARROW.matches ? 20 : 9);
    if (o && "id" in o) return choose(o);
    if (sel) choose(null); else if (group >= 0) pickGroup(-1);
  });

  // a dragged company takes its subsidiaries along and stays where it is left
  let moving = 0;
  const step = () => {
    let left = false;
    for (const n of nodes) {
      const dx = n.tx - n.x, dy = n.ty - n.y;
      if (Math.abs(dx) + Math.abs(dy) < 0.1) { n.x = n.tx; n.y = n.ty; continue; }
      n.x += dx * 0.28; n.y += dy * 0.28; left = true;
    }
    drawn = 0; draw();
    moving = left ? requestAnimationFrame(step) : 0;
  };
  const settle = () => { if (REDUCED) for (const n of nodes) { n.x = n.tx; n.y = n.ty; } if (!moving) moving = requestAnimationFrame(step); };
  const shift = (n: Node, dx: number, dy: number) => { n.tx += dx; n.ty += dy; n.a = Math.atan2(n.ty, n.tx); for (const m of n.kids) shift(m, dx, dy); };
  svg.call(drag<SVGSVGElement, unknown>().clickDistance(4)
    .subject((ev) => { const o = hit(ev.sourceEvent.touches?.[0] ?? ev.sourceEvent); return o && "id" in o && o.k === 2 && (!ev.sourceEvent.touches || o === sel) ? o : undefined; })
    .on("start", () => { svg.classed("grab", true); })
    .on("drag", (ev) => { const n = ev.subject as Node; shift(n, ev.dx / T.k, ev.dy / T.k); n.x = n.tx; n.y = n.ty; over = n; settle(); })
    .on("end", () => { svg.classed("grab", false); }) as never);
  svg.call(cam as never).on("dblclick.zoom", null).style("touch-action", null);

  // ── lists and controls ──
  const groups = $("xp-groups"), found = $("xp-hits"), count = $("xp-count"), q = $<HTMLInputElement>("xp-q"), aid = $("xp-aid"), live = $("xp-live");
  const item = (n: Node) => `<li><button type="button" data-n="${nodes.indexOf(n)}"><span>${esc(n.l)}</span><span>${n.k === 2 && n.n ? money(n) : ""}</span></button></li>`;
  const byAid = (a: Node, b: Node) => a.k - b.k || (b.e ?? -1) - (a.e ?? -1) || a.l.localeCompare(b.l);
  /** The address keeps the choice, so it can be shared and survives the change of language. */
  function remember() {
    const key = sel ? sel.id : group >= 0 ? `gruppo=${nodes.find((n) => n.g === group)!.b}` : "";
    try { history.replaceState(null, "", key ? `#${encodeURIComponent(key)}` : location.pathname + location.search); } catch { /* some browsers refuse on file:// */ }
  }
  function recall() {
    const key = decodeURIComponent(location.hash.slice(1)), n = nodes.find((n) => n.id === key), m = nodes.find((n) => `gruppo=${n.b}` === key);
    if (n) choose(n); else if (m) pickGroup(m.g);
  }
  function choose(n: Node | null) {
    sel = n; over = null;
    paint();
    live.textContent = n ? tip.innerText.replace(/\s*\n\s*/g, ", ") : "";
    remember();
    if (!n) return;
    // close enough to read the names, wide enough to keep its subsidiaries or its parent in view
    const kids = n.k === 2 ? n.kids : [], reach = Math.max(1, ...kids.map((m) => Math.hypot(m.x - n.x, m.y - n.y)));
    const side = (v: "x" | "y") => (NARROW.matches && kids.length ? (n[v] + sum(kids.map((m) => m[v])) / kids.length) / 2 : n[v]);      // a small screen is centred on the fan
    go(view(side("x"), side("y"), Math.max(T.k, Math.min(s0 * (NARROW.matches ? 2.4 : 1.9), (W / 2 - 24) / reach))));
    if (NARROW.matches) box.scrollIntoView({ block: "nearest", behavior: REDUCED ? "auto" : "smooth" });
  }
  function pickGroup(i: number, move = true) {
    group = i; sel = null; peek = -1;
    groups.querySelector(".xp-members")?.remove();
    for (const b of groups.querySelectorAll("button")) b.setAttribute("aria-pressed", String(Number(b.dataset.g) === i));
    const ns = nodes.filter((n) => n.g === i), li = groups.children[i];
    if (li) {
      li.insertAdjacentHTML("beforeend", `<ul class="xp-members">${ns.sort(byAid).map(item).join("")}</ul>`);
      const list = groups.parentElement!;
      list.scrollTo({ top: (li as HTMLElement).offsetTop - list.offsetTop - 24, behavior: REDUCED ? "auto" : "smooth" });
    }
    paint();
    remember();
    if (move) i < 0 ? go(home()) : frame(ns);
  }
  function seek(text: string) {
    const words = plain(text).split(/\s+/).filter(Boolean);
    if (words.length && group >= 0) pickGroup(-1, false);
    if (words.length && !hits) { sel = null; remember(); go(home()); }
    hits = words.length ? new Set(nodes.filter((n) => { const s = plain(`${n.l} ${n.f ?? ""}`); return words.every((w) => s.includes(w)); })) : null;
    const ns = [...(hits ?? [])].sort((a, b) => Number(plain(b.l).startsWith(words[0])) - Number(plain(a.l).startsWith(words[0])) || byAid(a, b));
    count.textContent = !hits ? "" : !ns.length ? tr("Nessun risultato", "No results") : ns.length === 1 ? tr("1 risultato", "1 result") : tr(`${ns.length} risultati`, `${ns.length} results`);
    found.innerHTML = ns.map(item).join("");
    found.hidden = !hits; groups.hidden = !!hits;
    box.parentElement!.classList.toggle("seeking", !!hits);
    paint();
  }
  q.addEventListener("input", () => seek(q.value));
  q.addEventListener("keydown", (ev) => {
    const first = found.querySelector("button");
    if (ev.key === "Enter" && first) { if (NARROW.matches) q.blur(); first.click(); }
    if (ev.key === "ArrowDown" && first) { ev.preventDefault(); first.focus(); }
    if (ev.key === "Escape") { q.value = ""; seek(""); }
  });
  const list = groups.parentElement!;
  const row = (ev: Event) => (ev.target as HTMLElement).closest<HTMLButtonElement>("button");
  list.addEventListener("click", (ev) => {
    const b = row(ev);
    if (b?.dataset.n) choose(nodes[Number(b.dataset.n)]);
    else if (b?.dataset.g) { const i = Number(b.dataset.g); pickGroup(i === group ? -1 : i); }
  });
  // pointing at a name previews it on the graph
  const preview = (ev: Event) => {
    const b = row(ev), i = b?.dataset.g && group < 0 ? Number(b.dataset.g) : -1, o = b?.dataset.n ? nodes[Number(b.dataset.n)] : null;
    if (i !== peek || o !== over) { peek = i; over = o; paint(); }
  };
  const leave = () => { if (peek >= 0 || over) { peek = -1; over = null; paint(); } };
  list.addEventListener("pointerover", (ev) => { if ((ev as PointerEvent).pointerType !== "touch") preview(ev); });
  list.addEventListener("pointerleave", leave);
  list.addEventListener("focusin", (ev) => { if ((ev.target as HTMLElement).matches(":focus-visible")) preview(ev); });
  list.addEventListener("focusout", leave);
  aid.addEventListener("click", () => { only = !only; aid.setAttribute("aria-pressed", String(only)); if (sel && !shown(sel)) sel = null; paint(); });
  $("xp-reset").addEventListener("click", () => {
    only = false; aid.setAttribute("aria-pressed", "false"); q.value = ""; seek("");
    for (const n of nodes) { n.tx = n.hx; n.ty = n.hy; n.a = Math.atan2(n.hy, n.hx); }
    settle(); pickGroup(-1);
  });
  addEventListener("keydown", (ev) => { if (ev.key === "Escape" && ev.target !== q) { if (sel) choose(null); else if (group >= 0) pickGroup(-1); } });
  const buttons = select(box).append("div").attr("class", "xp-zoom");
  for (const [label, d, by] of [[tr("Ingrandisci", "Zoom in"), "M12 5v14M5 12h14", 1.6], [tr("Riduci", "Zoom out"), "M5 12h14", 1 / 1.6]] as const)
    buttons.append("button").attr("type", "button").attr("aria-label", label).html(`<svg aria-hidden="true" viewBox="0 0 24 24"><path d="${d}"/></svg>`)
      .on("click", () => cam.scaleBy((REDUCED ? svg : (svg as any).transition().duration(250)) as never, by));

  document.fonts.ready.then(() => {
    resize();
    paint();
    new ResizeObserver(resize).observe(box);
    if (location.hash) recall();
  });
}

const stage = $("xp-stage");
if (stage) start(stage);
