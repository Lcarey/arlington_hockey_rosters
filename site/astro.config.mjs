// @ts-check
import { defineConfig } from 'astro/config';

// https://astro.build/config
// Output to repo-root docs/ for GitHub Pages.
// `base: './'` keeps hrefs relative so the site works from file:// and any subdirectory URL.
// Override for a fixed subpath: `ASTRO_BASE=/your-repo/` npm run build
const base = process.env.ASTRO_BASE ?? './';

export default defineConfig({
	site: process.env.ASTRO_SITE_URL || undefined,
	base,
	outDir: '../docs',
	build: {
		format: 'file',
		assets: '_assets',
	},
});
