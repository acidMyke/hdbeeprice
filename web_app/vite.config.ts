import { fileURLToPath } from 'node:url';

import tailwindcss from '@tailwindcss/vite';
import { devtools } from '@tanstack/devtools-vite';
import { tanstackRouter } from '@tanstack/router-plugin/vite';
import viteReact from '@vitejs/plugin-react';
import { msw } from 'msw/vite';
import { defineConfig, loadEnv } from 'vite';

// Used by builds without src/routes/preview, so that routeTree.gen.ts keeps the preview routes.
const BUILD_ROUTE_TREE = './.tanstack/routeTree.build.gen.ts';

export default defineConfig(({ command, mode }) => {
  // The dev server always has the preview pages, builds only with VITE_INCLUDE_PREVIEW_PAGE=true
  const { VITE_INCLUDE_PREVIEW_PAGE } = loadEnv(mode, process.cwd());
  const excludePreview = command === 'build' && VITE_INCLUDE_PREVIEW_PAGE !== 'true';

  return {
    server: {
      host: '127.0.0.1',
      port: 5001,
      strictPort: true,
      proxy: {
        '/api': {
          target: 'http://127.0.0.1:5000',
          changeOrigin: true,
          secure: false,
        },
      },
      watch: {
        awaitWriteFinish: {
          stabilityThreshold: 200,
          pollInterval: 50,
        },
      },
    },
    resolve: {
      tsconfigPaths: true,
      alias: excludePreview
        ? [{ find: /^\.\/routeTree\.gen$/, replacement: fileURLToPath(new URL(BUILD_ROUTE_TREE, import.meta.url)) }]
        : [],
    },
    plugins: [
      devtools(),
      tailwindcss(),
      tanstackRouter({
        target: 'react',
        routeToken: 'layout',
        autoCodeSplitting: true,
        ...(excludePreview && { routeFileIgnorePattern: '^preview$', generatedRouteTree: BUILD_ROUTE_TREE }),
      }),
      viteReact(),
      msw(),
    ],
  };
});
