import { useQuery } from "@tanstack/react-query";
import { statsApi } from "../api/endpoints";
import { applicationsKey } from "./useApplications";

// Nested under the applications key so any create/move/delete refreshes the dashboard too.
const key = (name: string, ...rest: unknown[]) => [...applicationsKey, "stats", name, ...rest] as const;

export const useSummary = () => useQuery({ queryKey: key("summary"), queryFn: statsApi.summary });
export const useFunnel = () => useQuery({ queryKey: key("funnel"), queryFn: statsApi.funnel });
export const useWeekly = (weeks = 12) =>
  useQuery({ queryKey: key("weekly", weeks), queryFn: () => statsApi.weekly(weeks) });
