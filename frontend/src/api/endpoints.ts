import { api } from "./client";

export type Status = "wishlist" | "applied" | "interview" | "offer" | "rejected";
export const STATUSES: Status[] = ["wishlist", "applied", "interview", "offer", "rejected"];

export interface User {
  id: string;
  email: string;
  created_at: string;
}

export interface Application {
  id: string;
  company: string;
  role: string;
  job_url: string | null;
  location: string | null;
  salary_min: number | null;
  salary_max: number | null;
  status: Status;
  position: number;
  applied_on: string | null;
  follow_up_on: string | null;
  notes: string | null;
  created_at: string;
  updated_at: string;
}

export interface ApplicationCreate {
  company: string;
  role: string;
  status?: Status;
  location?: string | null;
  job_url?: string | null;
  notes?: string | null;
}

export interface ApplicationPage {
  items: Application[];
  total: number;
  page: number;
  size: number;
}

export type SortKey =
  | "position"
  | "created_at" | "-created_at"
  | "company" | "-company"
  | "follow_up_on" | "-follow_up_on";

export interface ListParams {
  status?: Status;
  q?: string;
  sort?: SortKey;
  page: number;
  size: number;
}

export const authApi = {
  register: (email: string, password: string) =>
    api.post<User>("/auth/register", { email, password }).then((r) => r.data),
  login: (email: string, password: string) =>
    api.post<{ access_token: string }>("/auth/login", { email, password }).then((r) => r.data),
  logout: () => api.post("/auth/logout"),
  me: () => api.get<User>("/me").then((r) => r.data),
};

export const applicationsApi = {
  list: (params: ListParams) =>
    api.get<ApplicationPage>("/applications", { params }).then((r) => r.data),
  /** The board needs every card, so walk the pages (max 100 per request). */
  listAll: async (): Promise<Application[]> => {
    const size = 100;
    const first = await applicationsApi.list({ page: 1, size });
    const pages = Math.ceil(first.total / size);
    const rest = await Promise.all(
      Array.from({ length: Math.max(0, pages - 1) }, (_, i) => applicationsApi.list({ page: i + 2, size })),
    );
    return [first, ...rest].flatMap((p) => p.items);
  },
  create: (body: ApplicationCreate) =>
    api.post<Application>("/applications", body).then((r) => r.data),
  move: (id: string, status: Status, position: number) =>
    api.patch<Application>(`/applications/${id}/move`, { status, position }).then((r) => r.data),
  remove: (id: string) => api.delete(`/applications/${id}`),
};

export interface StatsSummary {
  total: number;
  by_status: Record<Status, number>;
  applied_count: number;
  responded_count: number;
  response_rate: number | null;
  avg_days_per_stage: Record<Status, number | null>;
}
export interface FunnelStage {
  stage: Status;
  count: number;
}
export interface WeeklyPoint {
  week_start: string; // YYYY-MM-DD, a Monday
  count: number;
}

export const statsApi = {
  summary: () => api.get<StatsSummary>("/stats/summary").then((r) => r.data),
  funnel: () => api.get<FunnelStage[]>("/stats/funnel").then((r) => r.data),
  weekly: (weeks = 12) => api.get<WeeklyPoint[]>("/stats/weekly", { params: { weeks } }).then((r) => r.data),
};

export interface Reminder {
  id: string;
  application_id: string;
  remind_at: string;
  sent: boolean;
}

export const remindersApi = {
  create: (applicationId: string, remindAt: Date) =>
    api
      .post<Reminder>(`/applications/${applicationId}/reminders`, { remind_at: remindAt.toISOString() })
      .then((r) => r.data),
  remove: (id: string) => api.delete(`/reminders/${id}`),
};

export interface Resume {
  id: string;
  title: string;
  text_content: string;
}
export interface KeywordHit {
  keyword: string;
  count: number;
  weight: number;
}
export interface RoleHit {
  keyword: string;
  count: number;
  matched: boolean;
}
export interface JdMatchResult {
  score: number;
  matched: KeywordHit[];
  missing: KeywordHit[];
  roles: RoleHit[];
}

export const resumesApi = {
  list: () => api.get<Resume[]>("/resumes").then((r) => r.data),
  create: (title: string, text_content: string) =>
    api.post<Resume>("/resumes", { title, text_content }).then((r) => r.data),
  remove: (id: string) => api.delete(`/resumes/${id}`),
};

export const jdMatchApi = {
  match: (resume_id: string, job_description: string) =>
    api.post<JdMatchResult>("/jd-match", { resume_id, job_description }).then((r) => r.data),
};
