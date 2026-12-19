import { type MouseEvent, useRef, useState } from "react";
import { REDUCED, short } from "./lib";
import { Ranked } from "./Ranked";
import { Years } from "./Years";

type Series = { k: string; label: string; c: string };
export type DrillSpec = {
  rows: { l: string; v: number; tip?: string[]; id?: string }[]; unit: string; dec?: number; years: string[]; series: Series[]; partial?: string;
  /** Detail by row id. `info` is the line under the name; without `v` (amounts by year for each series) the `none` line takes the chart's place. */
  firms: Record<string, { name: string; info?: string; v?: Record<string, number[]> }>; none?: string;
};

/** A ranked list whose rows open the year-by-year detail beside it. */
export function Drill({ rows, unit, dec = 2, years, series, firms, partial, none }: DrillSpec) {
  const [id, setId] = useState(rows.find((r) => r.id && firms[r.id])?.id ?? "");
  const list = useRef<HTMLDivElement>(null);
  const detail = useRef<HTMLDivElement>(null);
  const f = firms[id];
  const used = series.filter((s) => f?.v?.[s.k]?.some((x) => x >= 0.0005));

  function pick(next?: string) {
    if (!(next && firms[next])) return;
    setId(next);
    // On narrow screens the detail sits below the list: bring it into view.
    if (detail.current!.offsetTop >= list.current!.offsetTop + list.current!.offsetHeight) {
      requestAnimationFrame(() => detail.current?.scrollIntoView({ behavior: REDUCED ? "auto" : "smooth", block: "nearest" }));
    }
  }
  // The bars are one drawing laid over the list, so a click on them has to be matched to its row.
  function pickBar(e: MouseEvent<HTMLDivElement>) {
    const box = e.currentTarget.getBoundingClientRect();
    pick(rows[Math.floor(((e.clientY - box.top) / box.height) * rows.length)]?.id);
  }

  return (
    <div className="drill">
      <div className="rank" ref={list} style={{ "--rows": rows.length } as never}>
        <ol>
          {rows.map((r) => (
            <li key={r.l} onClick={() => pick(r.id)}>
              {r.id && firms[r.id] ? <button aria-pressed={r.id === id} className="l" type="button">{r.l}</button> : <span className="l">{r.l}</span>}
              <span className="v">{short(r.v, dec)}</span>
            </li>
          ))}
        </ol>
        <div className="rank-bars" onClick={pickBar}><Ranked dec={dec} rows={rows.map((r) => ({ ...r, c: r.id === id ? "var(--s0)" : "var(--s2)" }))} unit={unit} /></div>
      </div>
      {f && (
        <div aria-live="polite" className="drill-one" ref={detail}>
          <h4>{f.name}</h4>
          {f.info && <p>{f.info}</p>}
          {f.v ? (
            <>
              <div className="key">{used.map((s) => <span key={s.k}><i style={{ background: s.c }} />{s.label}</span>)}</div>
              <div className="drill-plot"><Years dec={dec} key={id} partial={partial} series={used} unit={unit} v={f.v} years={years} /></div>
            </>
          ) : <p>{none}</p>}
        </div>
      )}
    </div>
  );
}
