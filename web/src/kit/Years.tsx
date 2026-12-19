import { m } from "motion/react";
import { useMemo } from "react";
import { Bar } from "@/components/charts/bar";
import { BarChart } from "@/components/charts/bar-chart";
import { ChartTooltip } from "@/components/charts/tooltip";
import { amount, Baseline, column, num, panel, REDUCED, short, Tip, type TipRow, tr, useCtx, useWidth } from "./lib";

type Series = { k: string; label: string; c: string };
export type YearsSpec = {
  years: string[]; series: Series[]; v: Record<string, number[]>;
  /** Second line on each cap, e.g. share of GDP. */
  cap2?: (string | null)[]; pct?: boolean; dec?: number; unit?: string; partial?: string; every?: number; caps?: "all" | "max";
};
type Row = { y: string; tot: number } & Record<string, unknown>;

function Labels({ cap2, partial, pct, every = 1, caps, dec, narrow }: { cap2?: YearsSpec["cap2"]; partial?: string; pct?: boolean; every?: number; caps: string; dec: number; narrow: boolean }) {
  const { barScale, bandWidth, innerHeight, yScale, data } = useCtx();
  const rows = data as Row[];
  const max = Math.max(...rows.map((r) => r.tot));
  return (
    <g pointerEvents="none">
      <Baseline />
      {rows.map((r, i) => {
        const x = (barScale(r.y) ?? 0) + bandWidth / 2;
        const top = yScale(pct ? 100 : r.tot);
        const show = i % every === 0;
        const cap = !pct && r.tot >= 0.005 && (caps === "all" || r.tot === max);
        return (
          <g key={r.y} transform={`translate(${x},0)`}>
            {show && <text className="ax" textAnchor="middle" y={innerHeight + 20}>{narrow ? `’${r.y.slice(2)}` : r.y}</text>}
            {partial === r.y && !narrow && <text className="ax" textAnchor="middle" y={innerHeight + 36}>{tr("parziale", "partial")}</text>}
            {cap && <text className="lb" textAnchor="middle" y={top - (cap2?.[i] && !narrow ? 24 : 8)}>{short(r.tot, narrow ? Math.min(dec, max < 100 ? 1 : 0) : dec)}</text>}
            {cap && cap2?.[i] && !narrow && <text className="ax" textAnchor="middle" y={top - 8}>{cap2[i]}</text>}
          </g>
        );
      })}
    </g>
  );
}

/** Shares printed inside segments that are tall enough to hold them. */
function Inside({ series }: { series: Series[] }) {
  const { barScale, bandWidth, yScale, data } = useCtx();
  return (
    <g pointerEvents="none">
      {(data as Row[]).map((r) => {
        let acc = 0;
        return series.map((s) => {
          const val = (r[s.k] as number) ?? 0;
          const y0 = yScale(acc), y1 = yScale(acc + val);
          acc += val;
          if (y0 - y1 < 20 || bandWidth < 24) return null;
          return <text className="lb" key={r.y + s.k} textAnchor="middle" x={(barScale(r.y) ?? 0) + bandWidth / 2} y={(y0 + y1) / 2 + 5}>{num(val)}</text>;
        });
      })}
    </g>
  );
}

/** Lines of page colour between segments. They are drawn over the columns, because the library's own
 *  stackGap adds its pixels to the height: with seven series a small year would look half as tall again. */
function Cuts({ series }: { series: Series[] }) {
  const { barScale, bandWidth, yScale, data } = useCtx();
  return (
    <m.g animate={{ opacity: 1 }} initial={{ opacity: REDUCED ? 1 : 0 }} pointerEvents="none" transition={{ delay: 0.5, duration: 0.2 }}>
      {(data as Row[]).map((r) => {
        const x = barScale(r.y) ?? 0;
        let acc = 0, below = 0;
        return series.map((s) => {
          const at = yScale(acc), tall = at - yScale(acc + ((r[s.k] as number) ?? 0));
          acc += (r[s.k] as number) ?? 0;
          if (!tall) return null;
          const cut = below >= 3 && tall >= 3;             // thinner segments are told apart by shade alone
          below = tall;
          return cut && <line key={s.k} stroke="var(--sheet)" strokeWidth={1.5} x1={x} x2={x + bandWidth} y1={at} y2={at} />;
        });
      })}
    </m.g>
  );
}

/** Stacked columns by year. Every cap carries its total, so there is no axis to read across to. */
export function Years({ years, series, v, cap2, pct, dec = 1, unit = tr("mld", "bn"), partial, every, caps = "all" }: YearsSpec) {
  const [ref, w] = useWidth<HTMLDivElement>();
  const rows = useMemo<Row[]>(() => years.map((y, i) => {
    const raw = series.map((s) => v[s.k][i] ?? 0);
    const tot = raw.reduce((a, b) => a + b, 0);
    return { y, tot, ...Object.fromEntries(series.map((s, j) => [s.k, pct ? (tot ? (raw[j] / tot) * 100 : 0) : raw[j]])) };
  }), [years, series, v, pct]);
  const narrow = w > 0 && w < 640 && w / years.length < 50;
  const band = w / years.length;
  return (
    <div ref={ref} style={{ height: "100%" }}>
      {w > 0 && (
        <BarChart animationDuration={REDUCED ? 0 : 600} aspectRatio="" barGap={1 - Math.min(64, band * 0.78) / band} className="h-full" data={rows} margin={{ top: pct ? 8 : cap2 && !narrow ? 48 : 28, right: 0, bottom: partial ? 44 : 28, left: 0 }} stackGap={0} stacked xDataKey="y">
          {series.map((s) => <Bar animate={!REDUCED} dataKey={s.k} fadedOpacity={0.35} fill={s.c} key={s.k} lineCap="butt" />)}
          {series.length > 1 && <Cuts series={series} />}
          <Labels cap2={cap2} caps={caps} dec={dec} every={every ?? (band < 26 ? 5 : 1)} narrow={narrow} partial={partial} pct={pct} />
          {pct && <Inside series={series} />}
          <ChartTooltip
            {...panel}
            content={({ point, index }) => {
              const p = point as Row;
              const f = column(pct ? [p.tot] : [...series.map((s) => p[s.k] as number), p.tot], dec);
              const list: TipRow[] = series.length > 1 ? series.filter((s) => (p[s.k] as number) > 0).map((s) => [s.c, pct ? `${num(p[s.k] as number, 0)}%` : f(p[s.k] as number), s.label]) : [];
              return <Tip head={p.y === partial ? `${p.y}, ${tr("dati parziali", "partial data")}` : p.y} rows={list} value={`${amount(f(p.tot), unit)}${cap2?.[index] ? `, ${cap2[index]}` : ""}`} />;
            }}
            showDatePill={false}
            showDots={false}
          />
        </BarChart>
      )}
    </div>
  );
}
