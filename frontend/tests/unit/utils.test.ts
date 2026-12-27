import { describe, expect, it } from "vitest";
import { formatINR, getStatusBadgeClass } from "@/lib/utils";

describe("formatINR", () => {
  it("formats Indian rupee amounts cleanly", () => {
    expect(formatINR(18999)).toBe("₹18,999");
    expect(formatINR("2499.50", 2)).toBe("₹2,499.50");
    expect(formatINR(0)).toBe("₹0");
  });
});

describe("getStatusBadgeClass", () => {
  it("returns emerald styling for delivered orders", () => {
    expect(getStatusBadgeClass("delivered")).toContain("emerald");
  });

  it("returns fallback styling for unknown statuses", () => {
    expect(getStatusBadgeClass("mystery_status")).toContain("stone");
  });
});
