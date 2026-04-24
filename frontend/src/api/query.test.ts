import { describe, expect, it } from "vitest";
import { buildTicketQuery } from "./client";

describe("buildTicketQuery", () => {
  it("omits empty filters", () => {
    expect(buildTicketQuery({})).toBe("");
  });

  it("includes only set values", () => {
    expect(buildTicketQuery({ category: "billing", q: " refund " })).toBe(
      "?category=billing&q=refund",
    );
  });
});
