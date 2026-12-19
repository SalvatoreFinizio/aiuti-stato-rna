import { m } from "motion/react";
import { useEffect, useMemo, useRef, useState } from "react";
import { Bar } from "@/components/charts/bar";
import { BarChart } from "@/components/charts/bar-chart";
import { ChartTooltip } from "@/components/charts/tooltip";
import { niceTicks, num, panel, REDUCED, Tip, tr, useCtx } from "./lib";

export type GapSpec = {
  /** a (ring) and b (dot) are shares in percent; `tip` adds lines to the tooltip. */
  rows: { l: string; code: string; a: number; b: number; tip?: string[] }[]; la: string; lb: string;
};
const THICK = 12, HEAD = 24;
const grow = { duration: REDUCED ? 0 : 0.6, ease: [0.22, 1, 0.36, 1] as [number, number, number, number] };

/** Ring, dot and the line between them, on the scale printed in the list's head row. */
function Marks({ rowH, stacked }: { rowH: number; stacked: boolean }) {
  const { barScale, bandWidth, yScale, data, hoveredBarIndex: at } = useCtx();
  const max = yScale.domain()[1];
  const ticks = [0, ...niceTicks(max, 5)], last = ticks[ticks.length - 1];
  const top = (rowH - THICK) / 2;                           // the first row starts here, see the offset below
  const tall = stacked ? 18 : rowH;                         // stacked rows keep the lines clear of the names
  return (
    <g pointerEvents="none">
      {ticks.map((t) => (
        // stacked rows leave no room of its own to the head's label, which sits over the last tick
        !(stacked && t === last) && <text className="ax" key={t} textAnchor={t === 0 ? "start" : t === max ? "end" : "middle"} x={yScale(t)} y={top - 8 - (stacked ? 12 : 0)}>{num(t)}%</text>
      ))}
      {(data as any[]).map((r, i) => {
        const y = (barScale(r.id) ?? 0) + bandWidth / 2, a = yScale(r.a), b = yScale(r.b);
        return (
          <g key={r.id} transform={`translate(0,${y})`}>
            {ticks.map((t) => <line key={t} stroke={t ? "var(--chart-grid)" : "var(--line-2)"} x1={yScale(t)} x2={yScale(t)} y1={-tall / 2} y2={tall / 2} />)}
            <g opacity={at == null || at === i ? 1 : 0.35}>
              <m.line animate={{ x2: b }} initial={{ x2: a }} stroke="var(--s2)" strokeWidth={2} transition={grow} x1={a} />
              <circle cx={a} fill="var(--sheet)" r={5} stroke="var(--s0)" strokeWidth={2} />
              <m.circle animate={{ cx: b }} fill="var(--s0)" initial={{ cx: a }} r={6} stroke="var(--sheet)" strokeWidth={1.5} transition={grow} />
            </g>
          </g>
        );
      })}
    </g>
  );
}

/** Two shares for each row of a ranked list and the distance between them, on one linear scale.
 *  Names and gaps are plain HTML in the page, as for Ranked: this draws the bar column only. */
export function Gap({ rows, la, lb }: GapSpec) {
  const ref = useRef<HTMLDivElement>(null);
  const [rowH, setRowH] = useState(0);
  useEffect(() => {
    const ro = new ResizeObserver(([e]) => setRowH(e.contentRect.height / rows.length));
    ro.observe(ref.current!);
    return () => ro.disconnect();
  }, [rows.length]);
  const data = useMemo(() => rows.map((r, i) => ({ ...r, id: String(i), hi: Math.max(r.a, r.b), lo: Math.min(r.a, r.b) })), [rows]);
  const gap = rowH ? 1 - THICK / rowH : 0;                  // same alignment with the HTML rows as in Ranked
  return (
    <div ref={ref} style={{ height: "100%", position: "relative" }}>
      {rowH > 0 && (
        <div style={{ position: "absolute", left: 0, right: 0, top: (-rowH * gap) / 2 - HEAD, height: rowH * (rows.length + gap) + HEAD }}>
          <BarChart animationDuration={0} aspectRatio="" barGap={gap} className="h-full" data={data} margin={{ top: HEAD, right: 0, bottom: 0, left: 0 }} orientation="horizontal" xDataKey="id">
            <Bar animate={false} baseKey="lo" dataKey="hi" fill="transparent" lineCap="butt" />
            <Marks rowH={rowH} stacked={rowH > 40} />
            <ChartTooltip
              {...panel}
              content={({ index }) => {
                const r = rows[index];
                if (!r) return null;
                const d = r.b - r.a;
                return (
                  <Tip head={`${r.l}, ${r.code}`} rows={[[null, `${num(r.a, 1)}%`, la], [null, `${num(r.b, 1)}%`, lb]]} value={`${d >= 0 ? "+" : "−"}${num(Math.abs(d), 1)} ${tr("punti", "points")}`}>
                    {r.tip?.map((t) => <div key={t}>{t}</div>)}
                  </Tip>
                );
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
