// @ts-check
import { defineConfig } from 'astro/config';

import node from '@astrojs/node';

// https://astro.build/config
export default defineConfig({
  server: { port: 3000 },

  vite: {
    server: {
      proxy: {
        '/api': 'http://localhost:8000',
        '/uploads': 'http://localhost:8000',
      }
    }
  },

  adapter: node({
    mode: 'standalone'
  })
});