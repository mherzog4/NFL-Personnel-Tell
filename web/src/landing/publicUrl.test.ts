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

describe("showcase tell links", () => {
  it("encodes the snapshot and tell so a copied address opens that analysis", () => {
    expect(
      tellAnalysisHref({
        snapshot: "2025-w22",
        tell: "ATL|2025|player_off:00-0036970:Kyle Pitts|personnel_11|early_down|pass|low",
      }),
    ).toBe(
      "?snapshot=2025-w22&tell=ATL%7C2025%7Cplayer_off%3A00-0036970%3AKyle+Pitts%7Cpersonnel_11%7Cearly_down%7Cpass%7Clow#tells",
    );
  });
});
