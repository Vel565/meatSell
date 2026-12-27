import { fileURLToPath, URL } from 'node:url'
import vue from '@vitejs/plugin-vue'
import tailwindcss from '@tailwindcss/vite'
import { defineConfig, type Plugin } from 'vite'
import { searchData } from './scripts/search-data'

/**
 * Картинка для ссылки в мессенджерах и данные о магазине для поисковиков. Им нужен полный адрес, поэтому при сборке задайте SITE_URL:
 * адрес сайта вместе с папкой, если он лежит не в корне домена.
 */
const linkPreview = (site = process.env.SITE_URL?.replace(/\/+$/, '')): Plugin => ({
  name: 'link-preview',
  transformIndexHtml() {
    if (!site) return []
    const meta = { 'og:url': `${site}/`, 'og:image': `${site}/og.jpg`, 'og:image:width': '1200', 'og:image:height': '630' }
    return [
      ...Object.entries(meta).map(([property, content]) => ({ tag: 'meta', attrs: { property, content }, injectTo: 'head' as const })),
      { tag: 'link', attrs: { rel: 'canonical', href: `${site}/` }, injectTo: 'head' },
      { tag: 'script', attrs: { type: 'application/ld+json' }, children: searchData(site), injectTo: 'head' }
    ]
  },
  buildEnd() {
    if (!site) this.warn('SITE_URL не задан: у ссылки на сайт в мессенджерах не будет картинки, а у поисковиков — данных о товарах')
  }
})

// https://vite.dev/config/
export default defineConfig({
  /** Для GitHub Pages нужен префикс /<репозиторий>/ — задайте его в BASE_PATH при сборке */
  base: process.env.BASE_PATH ?? '/',
  server: { port: 5174 },
  resolve: {
    alias: { '@': fileURLToPath(new URL('./src', import.meta.url)) }
  },
  plugins: [vue(), tailwindcss(), linkPreview()]
})
