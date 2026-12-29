import { defineConfig } from "vite";

// Static demo for GitHub Pages: relative asset paths (base "./") so the
// site works from a project subpath. The scenario snapshot is bundled at
// build time (src/data.json) and also copied to the output as
// snapshot.json; the page tries the fetch first and falls back to the
// bundled copy, so it renders with no server at all.
export default defineConfig({
  base: "./",
  build: {
    outDir: "../docs",
    emptyOutDir: true,
  },
});
