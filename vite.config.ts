import { defineConfig } from "vite";

// Serve small font subsets from the same origin under the existing CSP.
export default defineConfig({
  build: {
    assetsInlineLimit: (file) => (/\.woff2?$/.test(file) ? false : undefined),
  },
});
