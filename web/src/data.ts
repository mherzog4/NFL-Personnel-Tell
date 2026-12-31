import type { ExplorerManifest, TeamChunk } from "./types";

const DATA_ROOT = `${import.meta.env.BASE_URL}data`;

export async function loadManifest(): Promise<ExplorerManifest> {
  const response = await fetch(`${DATA_ROOT}/manifest.json`);
  if (!response.ok) {
    throw new Error(`Could not load explorer manifest (${response.status})`);
  }
  return (await response.json()) as ExplorerManifest;
}

export async function loadSnapshotManifest(path: string): Promise<ExplorerManifest> {
  const response = await fetch(`${DATA_ROOT}/${path.replace(/\/$/, "")}/manifest.json`);
  if (!response.ok) {
    throw new Error(`Could not load snapshot manifest (${response.status})`);
  }
  return (await response.json()) as ExplorerManifest;
}

export async function loadTeamChunk(team: string, snapshotPath = ""): Promise<TeamChunk> {
  const prefix = snapshotPath ? `${snapshotPath.replace(/\/$/, "")}/` : "";
  const response = await fetch(`${DATA_ROOT}/${prefix}teams/${team}.json`);
  if (!response.ok) {
    throw new Error(`Could not load ${team} tells (${response.status})`);
  }
  return (await response.json()) as TeamChunk;
}

export function downloadBlob(filename: string, blob: Blob): void {
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.click();
  URL.revokeObjectURL(url);
}
