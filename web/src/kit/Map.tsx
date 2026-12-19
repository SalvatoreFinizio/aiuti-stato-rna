import { geoMercator } from "d3-geo";
import type { FeatureCollection } from "geojson";
import { useEffect, useMemo, useRef, useState } from "react";
import { ChoroplethChart, ChoroplethFeatureComponent, ChoroplethTooltip } from "@/components/charts/choropleth";
import { useChoroplethInteraction, useChoroplethStable } from "@/components/charts/choropleth/choropleth-context";
import { PatternPreset } from "@/components/charts/pattern-preset";
import { amount, num, panel, REDUCED, Tip, tr } from "./lib";

type Metric = { k: string; label: string; legend: string; list: string; pre?: string; suf?: string; dec: number;
  /** Decimals for a single year, when its amounts are much smaller than the total's. */
  yearDec?: number;
  /** Written after the number in the tooltip only: the list and the legend have it in their title. */
  unit?: string };
export type MapSpec = {
  geo: "regions" | "provinces"; names: Record<string, string>; metrics: Metric[]; years?: string[]; all?: string;
  v: Record<string, Record<string, Record<string, number>>>; sums?: Record<string, string>;
  tip?: Record<string, Record<string, Record<string, string>>>; top: number; nodata?: string;
};
declare global { interface Window { RNA_GEO?: Record<string, FeatureCollection> } }

const RAMP = [1, 2, 3, 4, 5].map((i) => `var(--chart-scale-0${i})`);
const quintiles = (vals: number[]) => {
  const s = [...vals].sort((a, b) => a - b);
  return [0.2, 0.4, 0.6, 0.8].map((q) => s[Math.max(0, Math.ceil(s.length * q) - 1)]);
};

/** Shares the hovered area between the map and the list beside it. */
function HoverSync({ at, onChange }: { at: number | null; onChange: (i: number | null) => void }) {
  const { hoveredFeatureIndex, setHoveredFeatureIndex } = useChoroplethInteraction();
  useEffect(() => { onChange(hoveredFeatureIndex); }, [hoveredFeatureIndex, onChange]);
  useEffect(() => { setHoveredFeatureIndex(at); }, [at, setHoveredFeatureIndex]);
  // A fast pointer can leave the tooltip on an area it only crossed: once it rests, re-enter the area below it.
  const { featurePaths } = useChoroplethStable();
  const now = useRef(hoveredFeatureIndex);
  now.current = hoveredFeatureIndex;
  useEffect(() => {
    let id = 0;
    const settle = (e: MouseEvent) => {
      clearTimeout(id);
      id = window.setTimeout(() => {
        const el = document.elementFromPoint(e.clientX, e.clientY);
        const i = featurePaths.indexOf(el?.getAttribute("d") ?? "");
        if (i >= 0 && i !== now.current) el!.dispatchEvent(new MouseEvent("mouseover", { bubbles: true }));
      }, 40);
    };
    document.addEventListener("mousemove", settle);
    return () => { clearTimeout(id); document.removeEventListener("mousemove", settle); };
  }, [featurePaths]);
  return null;
}

const Play = ({ on }: { on: boolean }) => (
  <svg aria-hidden="true" fill="none" stroke="currentColor" strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} viewBox="0 0 24 24">
    {on ? <><rect height={14} rx={1} width={4} x={6} y={5} /><rect height={14} rx={1} width={4} x={14} y={5} /></> : <path d="M7 4.5v15l12-7.5z" />}
  </svg>
);

export function ItalyMap({ geo, names, metrics, years, all, v, sums, tip, top, nodata }: MapSpec) {
  const fc = window.RNA_GEO?.[geo];
  const [metric, setMetric] = useState(metrics[0]);
  const [year, setYear] = useState("all");
  const [playing, setPlaying] = useState(false);
  const [over, setOver] = useState<number | null>(null);      // from the map
  const [point, setPoint] = useState<number | null>(null);    // from the list
  const stage = useRef<HTMLDivElement>(null);
  const [size, setSize] = useState<[number, number] | null>(null);
  useEffect(() => {
    const ro = new ResizeObserver(([e]) => setSize([e.contentRect.width, e.contentRect.height]));
    ro.observe(stage.current!);
    return () => ro.disconnect();
  }, []);
  useEffect(() => {
    if (!(playing && years)) return;
    const id = setInterval(() => setYear((y) => {
      const i = years.indexOf(y);
      if (i === years.length - 1) { setPlaying(false); return y; }
      return years[i + 1];
    }), 1400);
    return () => clearInterval(id);
  }, [playing, years]);

  const vals = v[metric.k][year] ?? {};
  const bins = useMemo(() => quintiles(Object.values(vals).filter((x) => x > 0)), [vals]);
  const ids = useMemo(() => fc?.features.map((f) => String(f.properties?.id)) ?? [], [fc]);
  const list = useMemo(() => Object.entries(vals).filter(([, x]) => x > 0).sort((a, b) => b[1] - a[1]), [vals]);
  const fit = useMemo(() => {
    if (!(fc && size)) return null;
    const p = geoMercator().fitExtent([[4, 4], [size[0] - 4, size[1] - 4]], fc);
    return { scale: p.scale(), translate: p.translate() as [number, number] };
  }, [fc, size]);
  const cls = (x?: number) => (x === undefined ? -1 : bins.filter((b) => x > b).length);      // an amount that rounds to zero is in the lowest class
  const maxV = list[0]?.[1] ?? 0;
  // a single year gets more decimals, and one more when even the largest amount is under 0.1
  const dec = year === "all" || metric.yearDec === undefined ? metric.dec : metric.yearDec + (maxV < 0.1 ? 1 : 0);
  const fmt = (x: number, d = dec) => `${metric.pre ?? ""}${x < 0.5 * 10 ** -d ? `<${num(10 ** -d, d)}` : num(x, d)}${metric.suf ?? ""}`;
  // the scale adds decimals until its limits differ
  const binDec = [dec, dec + 1, dec + 2].find((d) => bins[0] >= 0.5 * 10 ** -d && new Set(bins.map((b) => b.toFixed(d))).size === bins.length) ?? dec + 2;
  const hover = point ?? over;
  if (!fc) return null;
  return (
    <>
      <div className="ctl">
        {metrics.length > 1 && (
          <div aria-label={tr("Indicatore", "Indicator")} className="seg" role="group">
            {metrics.map((m) => <button aria-pressed={m.k === metric.k} key={m.k} onClick={() => setMetric(m)} type="button">{m.label}</button>)}
          </div>
        )}
        {years && (
          <div aria-label={tr("Anno", "Year")} className="seg" role="group">
            <button aria-pressed={year === "all"} onClick={() => { setPlaying(false); setYear("all"); }} type="button">{all}</button>
            {years.map((y) => <button aria-pressed={y === year} key={y} onClick={() => { setPlaying(false); setYear(y); }} type="button">{y}</button>)}
            <button className="play" onClick={() => { if (!playing) setYear(years[0]); setPlaying(!playing); }} type="button"><Play on={playing} />{playing ? tr("Ferma", "Stop") : tr("Scorri gli anni", "Play through the years")}</button>
          </div>
        )}
      </div>
      {sums && <p aria-live={playing ? "off" : "polite"} className="map-sum" dangerouslySetInnerHTML={{ __html: sums[year] }} />}
      <div className="map">
        <div>
          <div className="map-stage" ref={stage}>
            {fit && (
              <ChoroplethChart animationDuration={REDUCED ? 0 : 400} aspectRatio="" center={[0, 0]} className="h-full" data={fc as never} scale={fit.scale} translate={fit.translate}>
                <ChoroplethFeatureComponent
                  fadedOpacity={0.5}
                  getFeatureColor={(_, i) => { const c = cls(vals[ids[i]]); return c < 0 ? "var(--sheet-2)" : RAMP[c]; }}
                  getFeaturePattern={(_, i) => (vals[ids[i]] === undefined ? `nodata-${geo}` : null)}
                  patterns={<PatternPreset color="var(--s3)" id={`nodata-${geo}`} preset="diagonal-up" />}
                  stroke="var(--sheet)"
                  strokeWidth={0.75}
                />
                <ChoroplethTooltip
                  content={({ index }) => {
                    const id = ids[index], x = vals[id], r = list.findIndex(([k]) => k === id);
                    return (
                      <Tip head={names[id] ?? id} value={x === undefined ? undefined : amount(fmt(x), metric.unit ?? "")}>
                        {x === undefined ? <div>{nodata}</div> : r >= 0 && <div>{tr(`${r + 1}ª su ${list.length}`, `${r + 1} of ${list.length}`)}</div>}
                        {tip?.[metric.k]?.[year]?.[id] && <div>{tip[metric.k][year][id]}</div>}
                      </Tip>
                    );
                  }}
                  {...panel}
                />
                <HoverSync at={point} onChange={setOver} />
              </ChoroplethChart>
            )}
          </div>
          <div aria-hidden="true" className="map-scale">
            {RAMP.map((c, i) => <span key={c}><i style={{ background: c }} /><b>{tr("fino a ", "up to ")}</b>{fmt(i < 4 ? bins[i] ?? 0 : maxV, binDec)}</span>)}
          </div>
          <p className="map-note">{metric.legend}</p>
        </div>
        <div className="rank plain">
          <div className="rank-head">{metric.list}</div>
          <ol>
            {list.slice(0, top).map(([id, x]) => {
              const i = ids.indexOf(id);
              return (
                <li key={id} onMouseEnter={() => setPoint(i)} onMouseLeave={() => setPoint(null)} style={{ background: hover === i ? "var(--sheet-2)" : undefined }}>
                  <span className="l">{names[id] ?? id}</span>
                  <span className="v">{fmt(x)}</span>
                </li>
              );
            })}
          </ol>
        </div>
      </div>
    </>
  );
}
