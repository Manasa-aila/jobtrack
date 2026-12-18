import { Bar, BarChart, CartesianGrid, LabelList, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import type { FunnelStage } from "../../api/endpoints";
import { ChartCard } from "./ChartCard";
import { conversionFromPrevious, formatPercent } from "./format";

const AXIS = { fontSize: 12, fill: "var(--text-secondary)" };

export function FunnelChart({ data }: { data: FunnelStage[] }) {
  const rows = data.map((d) => ({ ...d, conversion: conversionFromPrevious(data, d.stage) }));
  return (
    <ChartCard
      title="Stage funnel"
      subtitle="Applications that ever reached each stage"
      chart={
        <div role="img" aria-label="Bar chart of applications that reached each stage" style={{ height: 260 }}>
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={rows} layout="vertical" margin={{ top: 4, right: 40, bottom: 0, left: 8 }}>
              <CartesianGrid horizontal={false} stroke="var(--grid)" strokeWidth={1} />
              <XAxis type="number" allowDecimals={false} tick={AXIS} tickLine={false} axisLine={false} />
              <YAxis type="category" dataKey="stage" width={72} tick={AXIS} tickLine={false} axisLine={{ stroke: "var(--grid)" }} />
              <Tooltip
                cursor={{ fill: "var(--grid)", opacity: 0.5 }}
                contentStyle={{ borderRadius: 8, border: "1px solid var(--border)" }}
                formatter={(v: number, _n, item) => {
                  const conv = (item.payload as { conversion: number | null }).conversion;
                  return [conv === null ? v : `${v} (${formatPercent(conv)} of previous stage)`, "Applications"];
                }}
              />
              <Bar dataKey="count" fill="var(--series-1)" radius={[0, 4, 4, 0]} maxBarSize={24} isAnimationActive={false}>
                <LabelList dataKey="count" position="right" style={{ fontSize: 12, fill: "var(--text-primary)" }} />
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      }
      table={
        <table className="data-table">
          <thead><tr><th>Stage</th><th>Applications</th><th>Of previous stage</th></tr></thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.stage}><td>{r.stage}</td><td>{r.count}</td><td>{formatPercent(r.conversion)}</td></tr>
            ))}
          </tbody>
        </table>
      }
    />
  );
}
