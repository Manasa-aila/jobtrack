import { describe, expect, it } from "vitest";
import type { FunnelStage } from "../../api/endpoints";
import { conversionFromPrevious, formatDays, formatPercent, formatWeek } from "./format";

describe("format", () => {
  it("formats weeks without time-zone drift", () => {
    expect(formatWeek("2026-12-14")).toBe("Dec 14");
    expect(formatWeek("2026-01-05")).toBe("Jan 5");
  });
  it("formats percentages and days, with a dash for no data", () => {
    expect(formatPercent(null)).toBe("—");
    expect(formatPercent(0.5)).toBe("50%");
    expect(formatPercent(2 / 3)).toBe("67%");
    expect(formatDays(null)).toBe("—");
    expect(formatDays(4.5)).toBe("4.5 d");
    expect(formatDays(12.4)).toBe("12 d");
  });
});

describe("conversionFromPrevious", () => {
  const funnel: FunnelStage[] = [
    { stage: "wishlist", count: 10 }, { stage: "applied", count: 8 }, { stage: "interview", count: 2 },
    { stage: "offer", count: 0 }, { stage: "rejected", count: 3 },
  ];
  it("compares each ladder stage to the one before it", () => {
    expect(conversionFromPrevious(funnel, "applied")).toBe(0.8);
    expect(conversionFromPrevious(funnel, "interview")).toBe(0.25);
    expect(conversionFromPrevious(funnel, "offer")).toBe(0);
  });
  it("is null for the first stage, rejected, and an empty predecessor", () => {
    expect(conversionFromPrevious(funnel, "wishlist")).toBeNull();
    expect(conversionFromPrevious(funnel, "rejected")).toBeNull();
    expect(conversionFromPrevious(funnel.map((f) => ({ ...f, count: 0 })), "applied")).toBeNull();
  });
});
