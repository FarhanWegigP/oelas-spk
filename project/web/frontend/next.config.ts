import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  /* config options here */
  // Bisa diganti untuk build uji tanpa menimpa build yang sedang dipakai server.
  distDir: process.env.NEXT_DIST_DIR || ".next",
  // Browser memanggil /api/... di domain yang sama; app/api/[...path]/route.ts meneruskannya
  // ke backend (lokal: 127.0.0.1:8000, Vercel: BACKEND_URL). Cukup satu link publik.
  cacheComponents: true,
  partialPrefetching: true,
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
};

export default nextConfig;
