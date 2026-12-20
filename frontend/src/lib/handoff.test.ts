import { beforeEach, describe, expect, it } from "vitest";
import { stashForWorkspace, takeForWorkspace } from "./handoff";

beforeEach(() => sessionStorage.clear());

describe("workspace handoff", () => {
  it("returns the stashed SQL once", () => {
    stashForWorkspace({ sql: "SELECT 1", question: "q" });
    expect(takeForWorkspace()).toEqual({ sql: "SELECT 1", question: "q" });
    expect(takeForWorkspace()).toBeNull();
  });
  it("ignores corrupt data", () => {
    sessionStorage.setItem("copilot.workspace.load", "{nope");
    expect(takeForWorkspace()).toBeNull();
  });
});
