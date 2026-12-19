import { curveLinear } from "d3-shape";
import { useMemo } from "react";
import { Line, LineChart } from "@/components/charts/line-chart";
import { ChartTooltip } from "@/components/charts/tooltip";
import { Baseline, niceTicks, num, panel, REDUCED, RightScale, Tip, useCtx, useWidth } from "./lib";

type Series = { k: string; label: string; c: string };
export type LinesSpec = {
  years: number[]; series: Series[]; v: Record<string, number[]>; tip?: string[][]; unit?: string; dec?: number;
  /** Last year with complete data: the lines are dashed from here on. */
  solidTo?: number;
};

function Axes({ ticks, unit, years, step }: { ticks: number[]; unit: string; years: number[]; step: number }) {
  const { xScale, innerHeight } = useCtx();
  return (
    <g>
      <RightScale suffix={unit} ticks={ticks} />
      <Baseline />
      {years.filter((y) => y % step === 0).map((y) => {
        const x = xScale(new Date(y, 0, 1));
        return (
          <g key={y} transform={`translate(${x},${innerHeight})`}>
            <line stroke="var(--ink)" y2={6} />
            <text className="ax" textAnchor={x < 16 ? "start" : "middle"} x={x < 16 ? -x : 0} y={20}>{y}</text>
          </g>
        );
      })}
    </g>
  );
}
// Bklit draws the layers it knows by this name outside the left-to-right reveal, where they are not clipped.
Axes.displayName = "Grid";

/** Yearly series on one scale. Straight segments: there is nothing between two years to curve through.
 *  Each series is two lines that meet in the `solidTo` year, the second one dashed. */
export function Lines({ years, series, v, tip, unit = "%", dec = 1, solidTo }: LinesSpec) {
  const [ref, w] = useWidth<HTMLDivElement>();
  const cut = solidTo ? years.indexOf(solidTo) : years.length;
  const rows = useMemo(() => years.map((y, i) => ({
    date: new Date(y, 0, 1),
    ...Object.fromEntries(series.flatMap((s) => [[s.k, i <= cut ? v[s.k][i] : undefined], [`${s.k}-late`, i >= cut ? v[s.k][i] : undefined]])),
  })), [years, series, v, cut]);
  const max = Math.max(...series.flatMap((s) => v[s.k]));
  const line = { animate: !REDUCED, curve: curveLinear, fadeEdges: false, showHighlight: false, strokeWidth: 3 };
  return (
    <div ref={ref} style={{ height: "100%" }}>
      {w > 0 && (
        <LineChart animationDuration={REDUCED ? 0 : 800} aspectRatio="" data={rows} margin={{ top: 12, right: 36, bottom: 28, left: 0 }} style={{ height: "100%" }}>
          <Axes step={w < 560 ? 10 : 5} ticks={niceTicks(max * 1.05, 4)} unit={unit} years={years} />
          {series.map((s) => <Line {...line} dataKey={s.k} key={s.k} stroke={s.c} />)}
          {cut < years.length - 1 && series.map((s) => <Line {...line} dataKey={`${s.k}-late`} key={`${s.k}-late`} stroke={s.c} strokeDasharray="3 6" />)}
          <ChartTooltip
            {...panel}
            content={({ index }) => (
              <Tip head={String(years[index])} rows={series.map((s) => [s.c, `${num(v[s.k][index], dec)}${unit}`, s.label])}>
                {tip?.[index]?.map((t) => <div key={t}>{t}</div>)}
              </Tip>
            )}
            dotHaloScale={0}
            dotSize={4}
            indicatorFadeEdges="none"
            showDatePill={false}
          />
        </LineChart>
      )}
    </div>
  );
}
