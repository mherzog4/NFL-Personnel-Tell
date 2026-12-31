import { describe, expect, it } from "vitest";
import {
  explorerBaseUrl,
  explorerDataUrl,
  manifestUrl,
  snapshotManifestUrl,
  teamChunkUrl,
} from "./data";

describe("explorer data URLs", () => {
  it("resolves snapshot files against the Vite base path", () => {
    expect(import.meta.env.BASE_URL).toBe("/nfl/");
    expect(explorerBaseUrl()).toBe("/nfl/");
    expect(manifestUrl()).toBe("/nfl/data/manifest.json");
    expect(teamChunkUrl("NE")).toBe("/nfl/data/teams/NE.json");
    expect(snapshotManifestUrl("snapshots/2025-w22")).toBe(
      "/nfl/data/snapshots/2025-w22/manifest.json",
    );
    expect(teamChunkUrl("BUF", "snapshots/2025-w22")).toBe(
      "/nfl/data/snapshots/2025-w22/teams/BUF.json",
    );
  });

  it("keeps root and relative bases usable when VITE_BASE_PATH is overridden", () => {
    expect(manifestUrl("/")).toBe("/data/manifest.json");
    expect(teamChunkUrl("KC", "", "/")).toBe("/data/teams/KC.json");
    expect(explorerDataUrl("/manifest.json", "./")).toBe("./data/manifest.json");
    expect(explorerBaseUrl("/nfl")).toBe("/nfl/");
  });
});
