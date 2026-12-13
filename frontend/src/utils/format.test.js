import { describe, expect, it } from "vitest";

import { dateTimeLocalToIso, formatDate, formatPrice } from "./format.js";

describe("format helpers", () => {
  it("formats prices using the configured currency", () => {
    expect(formatPrice(1234.5)).toBe(
      new Intl.NumberFormat("en-IN", {
        style: "currency",
        currency: "INR",
      }).format(1234.5),
    );
    expect(formatDate("2026-12-25T18:30:00+00:00")).not.toBe("");
  });

  it("converts datetime-local values to an ISO timestamp with the local offset", () => {
    const input = "2026-12-25T18:30";
    const localDate = new Date(input);
    const result = dateTimeLocalToIso(input);
    const offsetMinutes = -localDate.getTimezoneOffset();
    const sign = offsetMinutes >= 0 ? "+" : "-";
    const offset = `${sign}${String(Math.floor(Math.abs(offsetMinutes) / 60)).padStart(2, "0")}:${String(Math.abs(offsetMinutes) % 60).padStart(2, "0")}`;

    expect(result.endsWith(offset)).toBe(true);
    expect(Date.parse(result)).toBe(localDate.getTime());
  });

  it("returns an empty string for invalid datetime-local input", () => {
    expect(dateTimeLocalToIso("not-a-date")).toBe("");
  });
});
