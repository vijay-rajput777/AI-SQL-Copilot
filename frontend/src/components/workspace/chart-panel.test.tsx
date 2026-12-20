import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";
import { ChartPanel, toObjects } from "./chart-panel";

afterEach(cleanup);
const result = {
  columns: [{ name: "c", type: "string" }, { name: "n", type: "number" }],
  rows: [["a", 1], ["b", 2]],
  row_count: 2, truncated: false, duration_ms: 1,
};

describe("ChartPanel", () => {
  it("maps rows to keyed objects", () => {
    expect(toObjects(result)).toEqual([{ c: "a", n: 1 }, { c: "b", n: 2 }]);
  });
  it("explains when no chart fits", () => {
    render(<ChartPanel spec={null} result={result} />);
    expect(screen.getByText(/No chart fits/)).toBeTruthy();
  });
  it("labels the chart for screen readers", () => {
    render(<ChartPanel spec={{ type: "bar", x: "c", y: ["n"], reason: "r" }} result={result} />);
    expect(screen.getByRole("img", { name: "bar chart of n by c" })).toBeTruthy();
  });
});
