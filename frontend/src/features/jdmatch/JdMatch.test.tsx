import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { JdMatch } from "./JdMatch";

vi.mock("../../api/endpoints", () => ({
  resumesApi: { list: vi.fn(), create: vi.fn(), remove: vi.fn() },
  jdMatchApi: { match: vi.fn() },
}));
import { jdMatchApi, resumesApi } from "../../api/endpoints";

function renderIt() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter>
        <JdMatch />
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

describe("JdMatch", () => {
  beforeEach(() => vi.clearAllMocks());

  it("points to the resume page when there are no resumes", async () => {
    vi.mocked(resumesApi.list).mockResolvedValue([]);
    renderIt();
    const link = await screen.findByRole("link", { name: "Add one" });
    expect(link.getAttribute("href")).toBe("/resumes");
  });

  it("submits the chosen resume and shows score, matched and missing keywords", async () => {
    vi.mocked(resumesApi.list).mockResolvedValue([{ id: "r1", title: "Main", text_content: "python" }]);
    vi.mocked(jdMatchApi.match).mockResolvedValue({
      score: 62,
      matched: [{ keyword: "python", count: 3, weight: 9 }],
      missing: [{ keyword: "kubernetes", count: 1, weight: 3 }],
      roles: [{ keyword: "engineer", count: 1, matched: true }],
    });
    renderIt();
    fireEvent.change(await screen.findByLabelText("Job description"), { target: { value: "python kubernetes" } });
    fireEvent.click(screen.getByRole("button", { name: "Check match" }));

    await waitFor(() => expect(jdMatchApi.match).toHaveBeenCalledWith("r1", "python kubernetes"));
    await screen.findByText("62%");
    const chip = screen.getByTitle("Weight 3 (used 1× in the job description)");
    expect(chip.textContent).toContain("kubernetes");
    expect(chip.textContent).toContain("×3");
    expect(chip.className).toBe("chip-strong");
    expect(screen.getByText("Role words")).toBeTruthy();
    expect(screen.getByTitle("Role words are not scored").textContent).toContain("engineer");
    expect(screen.getByText("Missing (1)")).toBeTruthy();
    expect(screen.getByText("Matched (1)")).toBeTruthy();
  });
});
