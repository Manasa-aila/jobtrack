import type { FunnelStage } from "../../api/endpoints";

/** "2026-12-14" -> "Dec 14" (parsed as a plain date so time zones can't shift the day). */
export function formatWeek(iso: string): string {
  const [y, m, d] = iso.split("-").map(Number);
  return new Date(Date.UTC(y, m - 1, d)).toLocaleDateString("en-US", { month: "short", day: "numeric", timeZone: "UTC" });
}

export const formatPercent = (rate: number | null): string => (rate === null ? "—" : `${Math.round(rate * 100)}%`);

export const formatDays = (days: number | null): string =>
  days === null ? "—" : `${days < 10 ? Math.round(days * 10) / 10 : Math.round(days)} d`;

/** Share of the previous ladder stage that made it to this one, e.g. interview vs applied. */
export function conversionFromPrevious(funnel: FunnelStage[], stage: FunnelStage["stage"]): number | null {
  const ladder = funnel.filter((f) => f.stage !== "rejected");
  const i = ladder.findIndex((f) => f.stage === stage);
  if (i <= 0 || ladder[i - 1].count === 0) return null;
  return ladder[i].count / ladder[i - 1].count;
}
