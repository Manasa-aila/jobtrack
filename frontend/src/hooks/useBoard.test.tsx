import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { act, renderHook, screen, waitFor } from "@testing-library/react";
import type { ReactNode } from "react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { applicationsApi, type Application } from "../api/endpoints";
import { ToastProvider } from "../components/Toast";
import { boardKey, useMoveApplication } from "./useBoard";

const card = (id: string, status: Application["status"], position: number): Application => ({
  id, status, position, company: id, role: "r",
  job_url: null, location: null, salary_min: null, salary_max: null,
  applied_on: null, follow_up_on: null, notes: null, created_at: "", updated_at: "",
});

function setup(initial: Application[]) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false, gcTime: Infinity } } });
  qc.setQueryData(boardKey, initial);
  const wrapper = ({ children }: { children: ReactNode }) => (
    <QueryClientProvider client={qc}>
      <ToastProvider>{children}</ToastProvider>
    </QueryClientProvider>
  );
  return { qc, ...renderHook(() => useMoveApplication(), { wrapper }) };
}

afterEach(() => vi.restoreAllMocks());

describe("useMoveApplication", () => {
  it("updates the cache immediately, before the API answers", async () => {
    let resolve!: (a: Application) => void;
    vi.spyOn(applicationsApi, "move").mockReturnValue(new Promise((r) => (resolve = r)));
    const { qc, result } = setup([card("a", "wishlist", 1000)]);

    act(() => result.current.mutate({ id: "a", status: "interview", position: 42 }));

    await waitFor(() =>
      expect(qc.getQueryData<Application[]>(boardKey)?.[0]).toMatchObject({ status: "interview", position: 42 }),
    );
    expect(result.current.isPending).toBe(true); // API call still in flight
    resolve(card("a", "interview", 42));
  });

  it("rolls the cache back and shows a toast when the API call fails", async () => {
    vi.spyOn(applicationsApi, "move").mockRejectedValue(new Error("boom"));
    const { qc, result } = setup([card("a", "wishlist", 1000)]);

    act(() => result.current.mutate({ id: "a", status: "interview", position: 42 }));

    await waitFor(() => expect(result.current.isError).toBe(true));
    expect(qc.getQueryData<Application[]>(boardKey)?.[0]).toMatchObject({ status: "wishlist", position: 1000 });
    expect((await screen.findByRole("alert")).textContent).toMatch(/Couldn't move card/);
  });
});
