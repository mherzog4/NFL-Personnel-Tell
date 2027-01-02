import { describe, expect, it } from "vitest";
import { tellAnalysisHref } from "./openTell";
import { publicUrl } from "./publicUrl";

describe("public asset URLs", () => {
  it("resolves landing images against the Vite base path", () => {
    expect(publicUrl("images/league-top-tells-2026.webp")).toBe(
      "/nfl-personnel-tells/images/league-top-tells-2026.webp",
    );
    expect(publicUrl("og-homepage.jpg", "/")).toBe("/og-homepage.jpg");
    expect(publicUrl("/images/github-repo-mit.webp", "./")).toBe("./images/github-repo-mit.webp");
  });
});

describe("aha tell links", () => {
  it("encodes the snapshot and tell so a copied address opens that analysis", () => {
    expect(
      tellAnalysisHref({
        snapshot: "2026-w16-partial",
        tell: "CAR|2026|formation_PISTOL|early_down|rpo|high",
      }),
    ).toBe(
      "?snapshot=2026-w16-partial&tell=CAR%7C2026%7Cformation_PISTOL%7Cearly_down%7Crpo%7Chigh#tells",
    );
  });
});
