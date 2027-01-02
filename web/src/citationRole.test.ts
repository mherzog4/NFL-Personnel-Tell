import { describe, expect, it } from "vitest";
import { citationRoleLabel } from "./components/CitationTable";

describe("citation role labels", () => {
  it("distinguishes supporting plays from counter-examples", () => {
    expect(citationRoleLabel("support")).toBe("Support");
    expect(citationRoleLabel("counterexample")).toBe("Counter-example");
  });
});
