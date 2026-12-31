import type { ExplorerManifest, TeamChunk } from "./types";

export function explorerBaseUrl(base = import.meta.env.BASE_URL): string {
  if (!base) return "/";
  return base.endsWith("/") ? base : `${base}/`;
}

export function explorerDataUrl(path: string, base = import.meta.env.BASE_URL): string {
  const clean = path.replace(/^\/+/, "");
  return `${explorerBaseUrl(base)}data/${clean}`;
}

export function manifestUrl(base = import.meta.env.BASE_URL): string {
  return explorerDataUrl("manifest.json", base);
}

export function snapshotManifestUrl(path: string, base = import.meta.env.BASE_URL): string {
  return explorerDataUrl(`${path.replace(/\/$/, "")}/manifest.json`, base);
}

export function teamChunkUrl(
  team: string,
  snapshotPath = "",
  base = import.meta.env.BASE_URL,
): string {
  const prefix = snapshotPath ? `${snapshotPath.replace(/\/$/, "")}/` : "";
  return explorerDataUrl(`${prefix}teams/${team}.json`, base);
}

export async function loadManifest(): Promise<ExplorerManifest> {
  const response = await fetch(manifestUrl());
  if (!response.ok) {
    throw new Error(`Could not load explorer manifest (${response.status})`);
  }
  return (await response.json()) as ExplorerManifest;
}

export async function loadSnapshotManifest(path: string): Promise<ExplorerManifest> {
  const response = await fetch(snapshotManifestUrl(path));
  if (!response.ok) {
    throw new Error(`Could not load snapshot manifest (${response.status})`);
  }
  return (await response.json()) as ExplorerManifest;
}

export async function loadTeamChunk(team: string, snapshotPath = ""): Promise<TeamChunk> {
  const response = await fetch(teamChunkUrl(team, snapshotPath));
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
