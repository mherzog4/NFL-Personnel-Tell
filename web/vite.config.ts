import { defineConfig, type Plugin } from "vite";
import react from "@vitejs/plugin-react";

function explorerBasePath(): string {
  const raw = process.env.VITE_BASE_PATH ?? "/nfl-personnel-tells/";
  if (raw === "./" || raw === ".") return "./";
  const withLeading = raw.startsWith("/") ? raw : `/${raw}`;
  return withLeading.endsWith("/") ? withLeading : `${withLeading}/`;
}

function redirectBareBase(base: string): Plugin {
  const bare = base.endsWith("/") ? base.slice(0, -1) : base;
  const redirect = (
    req: { url?: string },
    res: { statusCode: number; setHeader: (name: string, value: string) => void; end: () => void },
    next: () => void,
  ) => {
    if (!bare || bare === "/") {
      next();
      return;
    }
    const url = req.url ?? "";
    if (url === bare || url.startsWith(`${bare}?`)) {
      res.statusCode = 301;
      res.setHeader("Location", `${bare}/${url.slice(bare.length)}`);
      res.end();
      return;
    }
    next();
  };

  return {
    name: "redirect-bare-explorer-base",
    configureServer(server) {
      server.middlewares.use(redirect);
    },
    configurePreviewServer(server) {
      server.middlewares.use(redirect);
    },
  };
}

const base = explorerBasePath();

export default defineConfig({
  plugins: [react(), redirectBareBase(base)],
  base,
  test: {
    environment: "jsdom",
    globals: true,
  },
});
