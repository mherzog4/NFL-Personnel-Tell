export function publicUrl(path: string, base = import.meta.env.BASE_URL): string {
  const prefix = !base ? "/" : base.endsWith("/") ? base : `${base}/`;
  return `${prefix}${path.replace(/^\/+/, "")}`;
}
