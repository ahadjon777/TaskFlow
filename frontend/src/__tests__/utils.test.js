import { describe, expect, it } from "vitest";
import { buildQuery } from "../api";
import { formatDate, formatDateTime, STATUS_LABELS } from "../labels";

describe("buildQuery", () => {
  it("drops empty values and turns true into 1", () => {
    expect(buildQuery({ q: "", status: "done", overdue: true, mine: false, page: 2 }))
      .toBe("status=done&overdue=1&page=2");
  });
  it("returns empty string for no params", () => {
    expect(buildQuery({})).toBe("");
    expect(buildQuery(undefined)).toBe("");
  });
});

describe("formatDate", () => {
  it("converts ISO date to dd.mm.yyyy", () => {
    expect(formatDate("2026-12-01")).toBe("01.12.2026");
  });
  it("shows a dash for empty values", () => {
    expect(formatDate(null)).toBe("—");
    expect(formatDateTime(null)).toBe("—");
  });
});

describe("status labels", () => {
  it("covers every status used by the API", () => {
    for (const key of ["new", "in_progress", "done", "cancelled"]) {
      expect(STATUS_LABELS[key]).toBeTruthy();
    }
  });
});
