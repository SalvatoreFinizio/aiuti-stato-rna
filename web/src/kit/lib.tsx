import { type ReactNode, useEffect, useRef, useState } from "react";
import { useChart } from "@/components/charts/chart-context";

export const EN = document.documentElement.lang === "en";
const LOCALE = EN ? "en-GB" : "it-IT";
/** Italian or English number: 1.234,5 / 1,234.5. "always" keeps 4-digit numbers grouped in Italian too. */
export const num = (n: number, d = 0) =>
  n.toLocaleString(LOCALE, { minimumFractionDigits: d, maximumFractionDigits: d, useGrouping: "always" as never });
/** Enough decimals to say something: 59.3, 0.42, <0.01. */
export const short = (n: number, d = 1) => (n > 0 && n < 0.005 ? `<${num(0.01, 2)}` : num(n, n !== 0 && Math.abs(n) < 1 ? 2 : d));
/** One format for numbers read in a column: if any is under 1, all get two decimals. */
export const column = (ns: number[], d = 1) => {
  const dec = ns.some((n) => n > 0 && n < 1) ? 2 : d;
  return (n: number) => (n > 0 && n < 0.005 ? `<${num(0.01, 2)}` : num(n, dec));
};
export const tr = (it: string, en: string) => (EN ? en : it);
/** A number with its unit: 15,0 mld, €15.0bn, 320 famiglie. */
export const amount = (s: string, unit = tr("mld", "bn")) =>
  unit !== "bn" ? `${s} ${unit}`.trim() : s.startsWith("<") ? `<€${s.slice(1)}bn` : `€${s}bn`;

const IT = "gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre".split(" ");
const ENM = "January February March April May June July August September October November December".split(" ");
export const monthName = (m: string) => `${(EN ? ENM : IT)[Number(m.slice(5, 7)) - 1]} ${m.slice(0, 4)}`;

export const REDUCED = matchMedia("(prefers-reduced-motion: reduce)").matches;

/** Width of an element, kept current. */
export function useWidth<T extends HTMLElement>() {
  const ref = useRef<T>(null);
  const [w, setW] = useState(0);
  useEffect(() => {
    if (!ref.current) return;
    const ro = new ResizeObserver(([e]) => setW(Math.round(e.contentRect.width)));
    ro.observe(ref.current);
    return () => ro.disconnect();
  }, []);
  return [ref, w] as const;
}

/** The chart context, loosely typed: our layers read scales that differ by chart root. */
export const useCtx = () => useChart() as any;

/** Horizontal hairlines with the scale on the right. `from` starts them further in, to keep space for text. */
export function RightScale({ ticks, from = 0, suffix = "" }: { ticks: number[]; from?: number | Date; suffix?: string }) {
  const { yScale, xScale, innerWidth } = useCtx();
  const x0 = from instanceof Date ? xScale(from) : from;
  return (
    <g>
      {ticks.map((t) => (
        <g key={t} transform={`translate(0,${yScale(t)})`}>
          <line stroke="var(--chart-grid)" x1={x0} x2={innerWidth} />
          <text className="ax" x={innerWidth + 8} y={4}>{num(t, Number.isInteger(t) ? 0 : 1)}{suffix}</text>
        </g>
      ))}
    </g>
  );
}

export function Baseline() {
  const { innerHeight, innerWidth } = useCtx();
  return <line stroke="var(--ink)" x1={0} x2={innerWidth} y1={innerHeight} y2={innerHeight} />;
}

/** Round ticks that stop at or below the top of the domain. */
export function niceTicks(max: number, n = 4) {
  const raw = max / n;
  const p = 10 ** Math.floor(Math.log10(raw));
  const step = [1, 2, 2.5, 5, 10].map((s) => s * p).find((s) => max / s <= n + 0.5) ?? 10 * p;
  return Array.from({ length: Math.floor(max / step + 1e-9) }, (_, i) => Number(((i + 1) * step).toPrecision(6)));
}

export type TipRow = [color: string | null, value: string, label: string];
export function Tip({ head, value, rows = [], children }: { head: ReactNode; value?: string; rows?: TipRow[]; children?: ReactNode }) {
  return (
    <div className="tip">
      <div className="tip-h">{head}</div>
      {value && <div className="tip-v">{value}</div>}
      {rows.map(([c, v, l]) => (
        <div className="tip-r" key={l}>
          {c && <i style={{ background: c }} />}
          <b>{v}</b>
          <span>{l}</span>
        </div>
      ))}
      {children}
    </div>
  );
}

/** Shared tooltip panel: hairline, small radius, one soft neutral shadow. */
export const panel = {
  panelStyle: { borderRadius: 4, border: "1px solid var(--line-2)", boxShadow: "0 8px 24px rgb(20 23 28 / 0.1)", backdropFilter: "none" },
  backgroundColor: "var(--sheet)",
} as const;
