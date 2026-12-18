import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import type { WeeklyPoint } from "../../api/endpoints";
import { ChartCard } from "./ChartCard";
import { formatWeek } from "./format";

const AXIS = { fontSize: 12, fill: "var(--text-secondary)" };

export function WeeklyChart({ data }: { data: WeeklyPoint[] }) {
  const rows = data.map((d) => ({ ...d, label: formatWeek(d.week_start) }));
  return (
    <ChartCard
      title="Applications per week"
      subtitle={`Added in each of the last ${data.length} weeks (weeks start Monday)`}
      chart={
        <div role="img" aria-label="Column chart of applications added per week" style={{ height: 260 }}>
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={rows} margin={{ top: 8, right: 8, bottom: 0, left: -16 }}>
              <CartesianGrid vertical={false} stroke="var(--grid)" strokeWidth={1} />
              <XAxis dataKey="label" tick={AXIS} tickLine={false} axisLine={{ stroke: "var(--grid)" }} interval="preserveStartEnd" />
              <YAxis allowDecimals={false} tick={AXIS} tickLine={false} axisLine={false} />
              <Tooltip
                cursor={{ fill: "var(--grid)", opacity: 0.5 }}
                formatter={(v: number) => [v, "Applications"]}
                labelFormatter={(l: string) => `Week of ${l}`}
                contentStyle={{ borderRadius: 8, border: "1px solid var(--border)" }}
              />
              <Bar dataKey="count" fill="var(--series-1)" radius={[4, 4, 0, 0]} maxBarSize={24} isAnimationActive={false} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      }
      table={
        <table className="data-table">
          <thead><tr><th>Week of</th><th>Applications</th></tr></thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.week_start}><td>{r.label}</td><td>{r.count}</td></tr>
            ))}
          </tbody>
        </table>
      }
    />
  );
}
