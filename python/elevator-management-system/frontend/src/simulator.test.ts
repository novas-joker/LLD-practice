import { describe, expect, it } from "vitest";

export function formatFloor(floor: number): string {
  return floor === 0 ? "G" : floor < 0 ? `B${Math.abs(floor)}` : String(floor);
}

describe("formatFloor", () => {
  it("formats ground and basement floors", () => {
    expect(formatFloor(0)).toBe("G");
    expect(formatFloor(-2)).toBe("B2");
  });

  it("formats upper floors", () => {
    expect(formatFloor(12)).toBe("12");
  });
});
