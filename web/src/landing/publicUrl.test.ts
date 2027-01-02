import { describe, expect, it } from "vitest";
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
