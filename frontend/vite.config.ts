import { defineConfig, loadEnv } from 'vite';
import { svelte } from '@sveltejs/vite-plugin-svelte';
export default defineConfig(({mode}) => {
  const env = loadEnv(mode, '.', 'GRIP_');
  return {
    plugins: [svelte()],
    server: { host: '127.0.0.1', proxy: { '/api': { target: env.GRIP_API_PROXY_TARGET || 'http://127.0.0.1:8080', changeOrigin: false } } },
    build: { target: 'es2022' },
  };
});
