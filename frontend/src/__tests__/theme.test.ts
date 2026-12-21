import { describe, expect, it } from "vitest";
import { statusBadgeClasses } from "@/lib/theme";

describe("statusBadgeClasses", () => {
  it("maps statuses to dark theme semantic colors", () => {
    expect(statusBadgeClasses("COMPLETED")).toContain("emerald");
    expect(statusBadgeClasses("FAILED")).toContain("red");
    expect(statusBadgeClasses("AWAITING_APPROVAL")).toContain("amber");
    expect(statusBadgeClasses("QUEUED")).toContain("sky");
  });
});
