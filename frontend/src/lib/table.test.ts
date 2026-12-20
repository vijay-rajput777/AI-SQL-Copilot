import { describe, expect, it } from "vitest";
import { pageCount, paginate, sortRows, toCsv } from "./table";

describe("sortRows", () => {
  const rows = [[3, "b"], [null, "x"], [1, "a"], [2, null]];
  it("sorts numbers ascending with NULLs last", () => {
    expect(sortRows(rows, 0, "asc").map((r) => r[0])).toEqual([1, 2, 3, null]);
  });
  it("keeps NULLs last when descending", () => {
    expect(sortRows(rows, 0, "desc").map((r) => r[0])).toEqual([3, 2, 1, null]);
  });
  it("does not mutate the input", () => {
    const copy = JSON.stringify(rows);
    sortRows(rows, 0, "asc");
    expect(JSON.stringify(rows)).toBe(copy);
  });
  it("sorts strings naturally", () => {
    expect(sortRows([["a10"], ["a2"]], 0, "asc")).toEqual([["a2"], ["a10"]]);
  });
});

describe("paging", () => {
  it("counts pages, minimum one", () => {
    expect(pageCount(0, 25)).toBe(1);
    expect(pageCount(51, 25)).toBe(3);
  });
  it("slices a page", () => {
    expect(paginate([1, 2, 3, 4, 5], 1, 2)).toEqual([3, 4]);
  });
});

describe("toCsv", () => {
  it("quotes commas, quotes and newlines", () => {
    expect(toCsv(["a", "b"], [["x,y", 'say "hi"'], ["l1\nl2", null]])).toBe(
      'a,b\r\n"x,y","say ""hi"""\r\n"l1\nl2",\r\n',
    );
  });
  it("neutralises formula injection in text but not numbers", () => {
    expect(toCsv(["v"], [["=1+1"], [-5], ["@x"]])).toBe("v\r\n'=1+1\r\n-5\r\n'@x\r\n");
  });
});
