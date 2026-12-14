import { defineConfig } from 'vite';

export default defineConfig({
  server: { proxy: { '/simulate': 'http://127.0.0.1:8000' } },
});
