import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";
import { ResultsTable } from "./results-table";

afterEach(cleanup);
const columns = [{ name: "name", type: "string" }, { name: "n", type: "number" }];
const rows = Array.from({ length: 60 }, (_, i) => [`row${i}`, i]);

const firstCell = () => within(screen.getAllByRole("row")[1]).getAllByRole("cell")[0].textContent;

describe("ResultsTable", () => {
  it("paginates 25 rows per page", () => {
    render(<ResultsTable columns={columns} rows={rows} />);
    expect(screen.getAllByRole("row")).toHaveLength(26); // header + 25
    expect(screen.getByText("Page 1 of 3")).toBeTruthy();
    fireEvent.click(screen.getByText("Next"));
    expect(screen.getByText("Page 2 of 3")).toBeTruthy();
    expect(firstCell()).toBe("row25");
  });
  it("sorts descending after two clicks on a header", () => {
    render(<ResultsTable columns={columns} rows={rows} />);
    const header = screen.getByRole("button", { name: "n" });
    fireEvent.click(header);
    fireEvent.click(header);
    expect(firstCell()).toBe("row59");
  });
  it("shows an empty state", () => {
    render(<ResultsTable columns={columns} rows={[]} />);
    expect(screen.getByText("No rows returned.")).toBeTruthy();
  });
});
