import { useEffect, useMemo, useState } from "react";
import { ComposedChart } from "@/components/charts/composed-chart";
import { SeriesBar } from "@/components/charts/series-bar";
import { ChartTooltip } from "@/components/charts/tooltip";
import { amount, Baseline, column, monthName, niceTicks, panel, REDUCED, RightScale, Tip, useCtx, useWidth } from "./lib";

type Series = { k: string; label: string; c: string };
type Note = { m: string; side: "left" | "right"; dx: number; dy: number; t: string; l?: string[]; s?: string };
export type MonthsSpec = { from: string; series: Series[]; v: Record<string, number[]>; notes?: Note[]; hero?: boolean };
type Row = { m: string; date: Date; tot: number } & Record<string, unknown>;

/** One label per year, where January starts. */
function YearTicks({ rows, narrow }: { rows: Row[]; narrow: boolean }) {
  const { xScale, innerHeight, innerWidth } = useCtx();
  const years = [...new Set(rows.map((r) => r.m.slice(0, 4)))];
  const x = (y: string) => Math.max(0, xScale(new Date(Number(y), 0, 1)) ?? 0);
  return (
    <g>
      <Baseline />
      {years.map((y, i) => {
        const left = i ? x(y) : 0;
        const last = i + 1 === years.length;
        const room = (last ? innerWidth : x(years[i + 1])) - left;
        return (
          <g key={y} transform={`translate(${left},${innerHeight})`}>
            <line stroke="var(--ink)" y2={8} />
            {room > (last ? 8 : 22) && <text className="ax" x={narrow ? 4 : 6} y={20}>{room < 44 ? `’${y.slice(2)}` : y}</text>}
          </g>
        );
      })}
    </g>
  );
}

function Notes({ notes, narrow }: { notes: Note[]; narrow: boolean }) {
  const { xScale, yScale, data } = useCtx();
  return (
    <g pointerEvents="none">
      {notes.map((n) => {
        const row = (data as Row[]).find((d) => d.m === n.m);
        if (!row) return null;
        const s = n.side === "right" ? 1 : -1;
        const dx = narrow ? Math.min(n.dx, 12) : n.dx;
        const tx = s * (dx + 8);
        const anchor = s > 0 ? "start" : "end";
        return (
          <g key={n.m} transform={`translate(${xScale(row.date)},${yScale(row.tot)})`}>
            <path d={`M${n.dy > 0 ? s * 6 : 0},${n.dy > 0 ? n.dy : -4} ${n.dy > 0 ? "" : `V${n.dy} `}H${s * dx}`} fill="none" stroke="var(--ink)" />
            <text className="nt halo" textAnchor={anchor} x={tx} y={n.dy + 5}>{narrow ? (n.s ?? n.t) : n.t}</text>
            {!narrow && n.l?.map((l, i) => (
              <text className="nl halo" key={l} textAnchor={anchor} x={tx} y={n.dy + 26 + i * 18}>{l}</text>
            ))}
          </g>
        );
      })}
    </g>
  );
}

/** Tells whether the pointer is on one of the first months, which on the homepage lie under the headline. */
function Under({ first, onChange }: { first: number; onChange: (low: boolean) => void }) {
  const { tooltipData } = useCtx();
  const low = tooltipData ? tooltipData.index < first : false;
  useEffect(() => onChange(low), [low, onChange]);
  return null;
}

/** Aid month by month, stacked: the skyline. */
export function Months({ from, series, v, notes = [], hero }: MonthsSpec) {
  const [ref, w] = useWidth<HTMLDivElement>();
  const rows = useMemo<Row[]>(() => {
    const [y0, m0] = from.split("-").map(Number);
    return v[series[0].k].map((_, i) => {
      const date = new Date(y0, m0 - 1 + i, 15);
      const vals = Object.fromEntries(series.map((s) => [s.k, v[s.k][i] ?? 0]));
      return { ...vals, date, m: `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, "0")}`, tot: series.reduce((a, s) => a + (v[s.k][i] ?? 0), 0) };
    });
  }, [from, series, v]);
  const max = Math.max(...rows.map((r) => r.tot));
  const narrow = w > 0 && w < 640;
  // On wide screens the home headline sits over the quiet years, so the scale starts after them.
  const over = hero && w > 1000;
  const start = over ? new Date(2021, 0, 24) : 0;
  const [low, setLow] = useState(false);
  return (
    <div ref={ref} style={{ height: "100%" }}>
      {w > 0 && (
        <ComposedChart animationDuration={REDUCED ? 0 : 900} aspectRatio="" barGap={0} data={rows} margin={{ top: 24, right: 36, bottom: 32, left: 0 }} maxBarSize={narrow ? 3 : 8} stacked style={{ height: "100%" }}>
          <RightScale from={start} ticks={niceTicks(max * 1.05, hero ? 6 : 4)} />
          {series.map((s) => <SeriesBar animate={!REDUCED} dataKey={s.k} fill={s.c} key={s.k} />)}
          <YearTicks narrow={narrow} rows={rows} />
          <Notes narrow={narrow} notes={notes} />
          {over && <Under first={rows.findIndex((r) => r.m >= "2020-11")} onChange={setLow} />}
          <ChartTooltip
            {...panel}
            content={({ point }) => {
              const p = point as Row;
              const f = column([...series.map((s) => p[s.k] as number), p.tot]);
              return <Tip head={monthName(p.m)} rows={series.length > 1 ? series.map((s) => [s.c, f(p[s.k] as number), s.label]) : []} value={amount(f(p.tot))} />;
            }}
            showCrosshair={!low}
            showDatePill={false}
            showDots={false}
            topOffset={low ? 430 : 0}
          />
        </ComposedChart>
      )}
    </div>
  );
}
