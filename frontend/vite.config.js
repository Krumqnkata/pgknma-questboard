/*
 * Настройки на Vite: инструментът, който събира React приложението.
 *
 *   npm run dev     за разработка на http://localhost:5173; промените се виждат веднага.
 *                   Заявките към API-то отиват към Django (python start.py трябва да работи).
 *   npm run build   готовите файлове отиват в backend/static/app/ и Django ги сервира.
 */
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Адресите, които обслужва Django, а не React.
const DJANGO = "http://127.0.0.1:8000";
const djangoPaths = ["/api", "/admin", "/static", "/school-logo", "/sponsor-logo", "/evidence", "/mission-files",
  "/manifest.webmanifest", "/sw.js", "/favicon.ico", "/offline"];

export default defineConfig(({ command }) => ({
  plugins: [react()],
  // Готовите файлове се сервират от Django под /static/app/; при разработка: от корена.
  base: command === "build" ? "/static/app/" : "/",
  build: {
    outDir: "../backend/static/app",
    emptyOutDir: true,
    assetsDir: "assets",
  },
  server: {
    port: 5173,
    // changeOrigin: false: Django вижда същия адрес като браузъра и CSRF защитата работи.
    proxy: Object.fromEntries(djangoPaths.map((path) => [path, { target: DJANGO, changeOrigin: false }])),
  },
}));
