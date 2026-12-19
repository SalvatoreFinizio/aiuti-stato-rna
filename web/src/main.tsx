// Mounts each chart described in the page. A chart is <div data-chart="kind"> holding its numbers as
// JSON; everything a reader needs without JavaScript (names, totals, tables) is already in the HTML.
import { MotionConfig } from "motion/react";
import type { ComponentType } from "react";
import { createRoot } from "react-dom/client";
import "./charts.css";
import { Drill } from "./kit/Drill";
import { Flow } from "./kit/Flow";
import { Gap } from "./kit/Gap";
import { Lines } from "./kit/Lines";
import { ItalyMap } from "./kit/Map";
import { Months } from "./kit/Months";
import { Ranked } from "./kit/Ranked";
import { Strips } from "./kit/Strips";
import { Years } from "./kit/Years";

const KINDS: Record<string, ComponentType<any>> = { months: Months, years: Years, ranked: Ranked, strips: Strips, lines: Lines, gap: Gap, flow: Flow, map: ItalyMap, drill: Drill };

function mount(el: HTMLElement) {
  if (el.dataset.on) return;
  el.dataset.on = "1";
  const Chart = KINDS[el.dataset.chart!];
  const json = el.querySelector("script")?.textContent;
  if (!(Chart && json)) return;
  createRoot(el).render(<MotionConfig reducedMotion="user"><Chart {...JSON.parse(json)} /></MotionConfig>);
}

const all = [...document.querySelectorAll<HTMLElement>("[data-chart]")];
const io = new IntersectionObserver((es) => { for (const e of es) if (e.isIntersecting) { io.unobserve(e.target); mount(e.target as HTMLElement); } }, { rootMargin: "400px 0px" });
for (const el of all) io.observe(el);
addEventListener("beforeprint", () => all.forEach(mount));
