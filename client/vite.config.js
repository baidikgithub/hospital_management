import { copyFileSync } from "node:fs";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

const server = process.env.API_URL ?? "http://127.0.0.1:8000";

// A static host answers unknown paths with 404.html. Making that the app itself lets
// links such as /staff and /t/<code> open directly and survive a refresh.
const openAnyPath = {
  name: "open-any-path",
  apply: "build",
  closeBundle: () => copyFileSync("dist/index.html", "dist/404.html"),
};

export default defineConfig({
  plugins: [react(), openAnyPath],
  server: {
    proxy: {
      "/api": server,
      "/ws": { target: server.replace("http", "ws"), ws: true },
    },
  },
});
