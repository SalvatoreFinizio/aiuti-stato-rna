import { useEffect, useMemo, useRef, useState } from "react";
import { Bar } from "@/components/charts/bar";
import { BarChart } from "@/components/charts/bar-chart";
import { ChartTooltip } from "@/components/charts/tooltip";
import { amount, column, panel, REDUCED, Tip, type TipRow } from "./lib";

export type RankedSpec = {
  /** `parts` splits the bar (same order as `series`); `tip` adds lines to the tooltip. */
  rows: { l: string; v: number; c?: string; parts?: number[]; tip?: string[] }[];
  series?: { label: string; c: string }[]; unit?: string; dec?: number;
};
const THICK = 12;

/** The bar column of a ranked list. Names and numbers are plain HTML in the page (see .rank in site.css). */
export function Ranked({ rows, series, unit = "", dec = 1 }: RankedSpec) {
  const ref = useRef<HTMLDivElement>(null);
  const [rowH, setRowH] = useState(0);
  useEffect(() => {
    const ro = new ResizeObserver(([e]) => setRowH(e.contentRect.height / rows.length));
    ro.observe(ref.current!);
    return () => ro.disconnect();
  }, [rows.length]);
  const least = Math.max(...rows.map((r) => r.v)) / 200;      // a bar never shorter than about 2px, so a small amount is not read as none
  const data = useMemo(() => rows.map((r, i) => ({ id: String(i), c: r.c ?? "var(--s1)", v: r.v > 0 ? Math.max(r.v, least) : r.v, ...Object.fromEntries((r.parts ?? []).map((p, j) => [`p${j}`, p])) })), [rows, least]);
  // A band scale pads both ends by `gap` of a step. Growing the chart by that much makes one
  // step equal one HTML row, and shifting it up by half centres each bar on its row.
  const gap = rowH ? 1 - THICK / rowH : 0;
  return (
    <div ref={ref} style={{ height: "100%", position: "relative" }}>
      {rowH > 0 && (
        <div style={{ position: "absolute", left: 0, right: 0, top: (-rowH * gap) / 2, height: rowH * (rows.length + gap) }}>
          <BarChart animationDuration={REDUCED ? 0 : 600} aspectRatio="" barGap={gap} className="h-full" data={data} margin={{ top: 0, right: 0, bottom: 0, left: 0 }} orientation="horizontal" stacked={Boolean(series)} xDataKey="id">
            {series
              ? series.map((s, j) => <Bar animate={!REDUCED} dataKey={`p${j}`} fadedOpacity={0.45} fill={s.c} key={s.label} lineCap="butt" stackGap={1} />)
              : <Bar animate={!REDUCED} colorKey="c" dataKey="v" fadedOpacity={0.45} fill="var(--s1)" lineCap="butt" />}
            <ChartTooltip
              {...panel}
              content={({ index }) => {
                const r = rows[index];
                if (!r) return null;
                const f = column([r.v, ...(series ? r.parts ?? [] : [])], dec);
                const list: TipRow[] = series && r.parts ? series.map((s, j) => [s.c, f(r.parts![j]), s.label]) : [];
                return <Tip head={r.l} rows={list} value={amount(f(r.v), unit)}>{r.tip?.map((t) => <div key={t}>{t}</div>)}</Tip>;
              }}
              showDatePill={false}
              showDots={false}
            />
          </BarChart>
        </div>
      )}
    </div>
  );
}
