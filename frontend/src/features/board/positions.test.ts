import { describe, expect, it } from "vitest";
import type { Application, Status } from "../../api/endpoints";
import { applyMove, computeDrop, groupByStatus, positionBetween, POSITION_STEP } from "./positions";

const card = (id: string, status: Status, position: number): Application => ({
  id, status, position, company: id, role: "r",
  job_url: null, location: null, salary_min: null, salary_max: null,
  applied_on: null, follow_up_on: null, notes: null, created_at: "", updated_at: "",
});

const apps = [
  card("a", "wishlist", 1000), card("b", "wishlist", 2000), card("c", "wishlist", 3000),
  card("x", "applied", 1000), card("y", "applied", 2000),
];

describe("positionBetween", () => {
  it("handles empty, start, end and middle", () => {
    expect(positionBetween(undefined, undefined)).toBe(POSITION_STEP);
    expect(positionBetween(undefined, 1000)).toBe(1000 - POSITION_STEP);
    expect(positionBetween(1000, undefined)).toBe(1000 + POSITION_STEP);
    expect(positionBetween(1000, 2000)).toBe(1500);
  });
});

describe("computeDrop", () => {
  const cols = groupByStatus(apps);

  it("moves down within a column: lands after the over-card", () => {
    // a over c -> order b, c, a
    expect(computeDrop(cols, "a", "c")).toEqual({ status: "wishlist", position: 3000 + POSITION_STEP });
    // a over b -> order b, a, c
    expect(computeDrop(cols, "a", "b")).toEqual({ status: "wishlist", position: 2500 });
  });

  it("moves up within a column: lands before the over-card", () => {
    // c over a -> order c, a, b
    expect(computeDrop(cols, "c", "a")).toEqual({ status: "wishlist", position: 1000 - POSITION_STEP });
    // c over b -> order a, c, b
    expect(computeDrop(cols, "c", "b")).toEqual({ status: "wishlist", position: 1500 });
  });

  it("drops into another column before the over-card", () => {
    expect(computeDrop(cols, "a", "y")).toEqual({ status: "applied", position: 1500 });
    expect(computeDrop(cols, "a", "x")).toEqual({ status: "applied", position: 1000 - POSITION_STEP });
  });

  it("drops on an empty column or a column header: appends", () => {
    expect(computeDrop(cols, "a", "offer")).toEqual({ status: "offer", position: POSITION_STEP });
    expect(computeDrop(cols, "a", "applied")).toEqual({ status: "applied", position: 2000 + POSITION_STEP });
  });

  it("returns null for no-ops and unknown ids", () => {
    expect(computeDrop(cols, "a", "a")).toBeNull();
    expect(computeDrop(cols, "nope", "b")).toBeNull();
    expect(computeDrop(cols, "a", "nope")).toBeNull();
  });
});

describe("applyMove", () => {
  it("changes only the moved card and does not mutate the input", () => {
    const next = applyMove(apps, "a", "offer", 5);
    expect(next.find((x) => x.id === "a")).toMatchObject({ status: "offer", position: 5 });
    expect(next.filter((x) => x.id !== "a")).toEqual(apps.filter((x) => x.id !== "a"));
    expect(apps[0].status).toBe("wishlist");
  });
});
