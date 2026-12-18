import { Link } from "react-router-dom";
import { STATUSES } from "../api/endpoints";
import { FunnelChart } from "../features/stats/FunnelChart";
import { formatDays, formatPercent } from "../features/stats/format";
import { StatTile } from "../features/stats/StatTile";
import { WeeklyChart } from "../features/stats/WeeklyChart";
import { useFunnel, useSummary, useWeekly } from "../hooks/useStats";

export function DashboardPage() {
  const summary = useSummary();
  const funnel = useFunnel();
  const weekly = useWeekly(12);

  if (summary.isError || funnel.isError || weekly.isError) {
    return <p className="error">Couldn't load your dashboard. Try refreshing the page.</p>;
  }
  if (!summary.data || !funnel.data || !weekly.data) {
    return (
      <>
        <h1>Dashboard</h1>
        <div className="stat-grid" aria-busy="true">
          {[0, 1, 2, 3].map((i) => <div key={i} className="stat-tile card skeleton"><div className="sk-line" /><div className="sk-card" /></div>)}
        </div>
      </>
    );
  }

  const s = summary.data;
  if (s.total === 0) {
    return (
      <>
        <h1>Dashboard</h1>
        <p className="card empty">
          Nothing to chart yet. <Link to="/board">Add your first application</Link> and your stats will appear here.
        </p>
      </>
    );
  }

  return (
    <>
      <h1>Dashboard</h1>
      <div className="stat-grid">
        <StatTile label="Total applications" value={s.total} />
        <StatTile
          label="Response rate"
          value={formatPercent(s.response_rate)}
          hint={s.applied_count ? `${s.responded_count} of ${s.applied_count} applied got a response` : "Applies once you move a card to Applied"}
        />
        <StatTile label="Interviewing now" value={s.by_status.interview} />
        <StatTile label="Offers" value={s.by_status.offer} />
      </div>

      <div className="chart-grid">
        <WeeklyChart data={weekly.data} />
        <FunnelChart data={funnel.data} />
      </div>

      <section className="card">
        <h2>Average days per stage</h2>
        <p className="muted">Over visits that have ended, i.e. the card moved on</p>
        <table className="data-table">
          <thead><tr><th>Stage</th><th>Avg time</th></tr></thead>
          <tbody>
            {STATUSES.map((st) => (
              <tr key={st}><td><span className={`badge ${st}`}>{st}</span></td><td>{formatDays(s.avg_days_per_stage[st])}</td></tr>
            ))}
          </tbody>
        </table>
      </section>
    </>
  );
}
