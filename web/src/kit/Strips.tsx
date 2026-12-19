import { useState } from "react";
import { BarSparkline } from "@/components/charts/sparkline";
import { short, tr, useWidth } from "./lib";

export type StripsSpec = {
  years: string[]; rows: { l: string; v: number[]; c?: string }[]; total?: string; dec?: number;
  /** Give each row its own scale. */
  own?: boolean;
  /** Print the value of every bar that can be seen, not only the tallest of the row. */
  all?: boolean;
};
const H = 52, TALL = 32;              // row height (as .strips .s in site.css) and tallest bar: the rest is for the label

/** Small multiples: one row of yearly bars per series, all on one scale, so a tall bar means the same everywhere.
 *  Point at a year to read that year's numbers in the right-hand column. */
export function Strips({ years, rows, total = tr("Totale", "Total"), dec = 1, own, all }: StripsSpec) {
  const [at, setAt] = useState<number | null>(null);
  const [head, w] = useWidth<HTMLSpanElement>();
  const top = Math.max(...rows.flatMap((r) => r.v));
  const room = w / years.length >= 27;                    // space for a value over each bar
  const skip = w > 0 && w / years.length < 21;            // no space for every year in the heading
  return (
    <>
      <div className="strips-head">
        <span className="l" />
        <span className="yrs" ref={head}>{years.map((y, i) => <span className={i === at ? "on" : ""} key={y}>{skip && i !== at && (years.length - 1 - i) % 2 ? "" : years.length > 8 ? `’${y.slice(2)}` : y}</span>)}</span>
        <span className="v">{at === null ? total : years[at]}</span>
      </div>
      {rows.map((r) => {
        const max = Math.max(...r.v);
        const peak = r.v.indexOf(max);
        const scale = (own ? max : top) || 1;
        const label = (v: number, i: number) => v >= 0.005 && (at === null ? i === peak || (all && room && v >= scale / 100) : all && i === at);
        return (
          <div key={r.l}>
            <span className="l">{r.l}</span>
            <span className="s">
              {/* no entrance: the sparkline animates a CSS clip path, which crashes the tab in Chrome 159 when the page jumps */}
              <BarSparkline animate={false} aria-label={`${r.l}: ${tr("massimo", "peak")} ${short(max, dec)}, ${years[peak]}`} barGap={8} barRadius={0} color={r.c ?? "var(--s1)"} crosshair={false} data={r.v.map((v) => ({ v: v >= 0.005 ? Math.max(v, scale / 22) : 0 }))} dataKey="v" dot={false} height={H} hoverIndex={at} inactiveOpacity={0.35} onHoverChange={setAt} padding={{ top: H - TALL, right: 0, bottom: 0, left: 0 }} yDomain={[0, scale]} />
              {r.v.map((v, i) => label(v, i) && <b key={years[i]} style={{ left: `${((i + 0.5) / years.length) * 100}%`, bottom: (v / scale) * TALL + 2 }}>{short(v, dec)}</b>)}
            </span>
            <span className="v">{short(at === null ? r.v.reduce((a, b) => a + b, 0) : r.v[at], dec)}</span>
          </div>
        );
      })}
    </>
  );
}
