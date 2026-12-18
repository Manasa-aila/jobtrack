import { useState, type ReactNode } from "react";

/** Chart + a "table view" toggle, so the numbers are reachable without reading the plot. */
export function ChartCard({
  title,
  subtitle,
  chart,
  table,
}: {
  title: string;
  subtitle: string;
  chart: ReactNode;
  table: ReactNode;
}) {
  const [asTable, setAsTable] = useState(false);
  return (
    <section className="card chart-card">
      <header className="chart-head">
        <div>
          <h2>{title}</h2>
          <p className="muted">{subtitle}</p>
        </div>
        <button type="button" className="link" aria-pressed={asTable} onClick={() => setAsTable((v) => !v)}>
          {asTable ? "View chart" : "View table"}
        </button>
      </header>
      {asTable ? table : chart}
    </section>
  );
}
