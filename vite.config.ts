import { fileURLToPath, URL } from 'node:url'
import vue from '@vitejs/plugin-vue'
import tailwindcss from '@tailwindcss/vite'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  /** Для GitHub Pages нужен префикс /<репозиторий>/ — задайте его в BASE_PATH при сборке */
  base: process.env.BASE_PATH ?? '/',
  server: { port: 5174 },
  resolve: {
    alias: { '@': fileURLToPath(new URL('./src', import.meta.url)) }
  },
  plugins: [vue(), tailwindcss()]
})
