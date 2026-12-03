import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// In development the screens run on Vite and ask the Python backend (va serve) for data.
export default defineConfig({
  plugins: [react()],
  server: { port: 5173, proxy: { "/api": "http://127.0.0.1:8765" } },
});
