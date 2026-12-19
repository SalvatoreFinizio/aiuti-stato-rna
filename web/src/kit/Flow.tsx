import { useMemo } from "react";
import { SankeyChart, SankeyLink, SankeyNode, SankeyTooltip } from "@/components/charts/sankey";
import { useSankey } from "@/components/charts/sankey/sankey-context";
import { amount, panel, REDUCED, short, Tip, useWidth } from "./lib";

type Node = { name: string; c: string; col: number };
export type FlowSpec = { nodes: Node[]; links: { source: number; target: number; value: number }[]; total?: number; pad?: number; left?: number; right?: number };

function Names({ last }: { last: number }) {
  const { nodes } = useSankey() as any;
  return (
    <g pointerEvents="none">
      {nodes.map((n: any) => {
        const end = n.col === last || n.col > 0;
        const side = n.col === 0 ? -1 : 1;
        const x = side < 0 ? n.x0 - 10 : n.x1 + 10;
        const mid = (n.y0 + n.y1) / 2;
        return (
          <text className={`halo ${end ? "" : ""}`} key={n.index} style={{ font: "400 14px/16px var(--font)", fill: "var(--ink-2)" }} textAnchor={side < 0 ? "end" : "start"} x={x} y={mid + 5}>
            <tspan style={{ fill: "var(--ink)", fontWeight: 500 }}>{n.name}</tspan>
            <tspan dx={6}>{short(n.value, n.value < 10 ? 1 : 0)}</tspan>
          </text>
        );
      })}
    </g>
  );
}

/** Where the money passes: thickness is billions of euro, colour follows the source. */
export function Flow({ nodes, links, pad = 14, left = 180, right = 190 }: FlowSpec) {
  const [ref, w] = useWidth<HTMLDivElement>();
  const data = useMemo(() => ({ nodes: nodes.map((n) => ({ ...n, category: "source" as never })), links }), [nodes, links]);
  const last = Math.max(...nodes.map((n) => n.col));
  const color = (n: any) => n.c as string;
  return (
    <div ref={ref} style={{ height: "100%" }}>
      {w > 0 && (
        <SankeyChart animationDuration={REDUCED ? 0 : 700} aspectRatio="" className="h-full" data={data} margin={{ top: 8, right, bottom: 8, left }} nodePadding={pad} nodeWidth={10}>
          <SankeyLink fadedOpacity={0.06} getLinkColor={(l: any) => l.source.c} strokeOpacity={0.28} useGradient={false} />
          <SankeyNode fadedOpacity={0.5} getNodeColor={color} lineCap={0} showLabels={false} />
          <Names last={last} />
          <SankeyTooltip
            linkContent={({ link }: any) => <Tip head={`${link.source.name} → ${link.target.name}`} value={amount(short(link.value))} />}
            nodeContent={({ node }: any) => <Tip head={node.name} value={amount(short(node.value))} />}
            panelStyle={panel.panelStyle}
          />
        </SankeyChart>
      )}
    </div>
  );
}
