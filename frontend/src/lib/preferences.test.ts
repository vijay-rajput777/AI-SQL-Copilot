import { afterEach, describe, expect, it } from "vitest";
import { loadPreferences, savePreferences } from "./preferences";

describe("preferences", () => {
  afterEach(() => localStorage.clear());

  it("round-trips saved values", () => {
    savePreferences({ provider: "gemini", models: { gemini: "gemini-2.0-flash" }, maxRows: 50, timeoutMs: 3000 });
    expect(loadPreferences()).toMatchObject({ provider: "gemini", maxRows: 50, timeoutMs: 3000 });
    expect(loadPreferences().models.gemini).toBe("gemini-2.0-flash");
  });

  it("drops values the backend would reject", () => {
    localStorage.setItem("copilot.preferences", '{"provider":"x","models":{"openai":"a/b"},"maxRows":0,"timeoutMs":5}');
    expect(loadPreferences()).toEqual({ models: {} });
  });
});
