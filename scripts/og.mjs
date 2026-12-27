/* eslint-env node */
/** yarn og — собирает public/og.jpg: картинку, которую мессенджеры показывают рядом со ссылкой на сайт */
import { statSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import sharp from 'sharp'

const path = (p) => fileURLToPath(new URL(`../${p}`, import.meta.url))
const W = 1200
const H = 630

/** Подвешенная продукция: ширина, левый край и длина шпагата, px */
const hanging = [
  { name: 'kolbasa', width: 250, left: 905, top: 0 },
  { name: 'rulet', width: 235, left: 655, top: 0 }
]
/** Тот же шрифт, что на сайте, но в TTF: WOFF из node_modules sharp не читает */
const font = {
  font: 'Dela Gothic One',
  fontfile: path('scripts/fonts/dela-gothic-one-cyrillic.ttf')
}
const label = (text, size, color) =>
  sharp({ text: { text: `<span foreground="${color}">${text}</span>`, ...font, font: `${font.font} ${size}`, dpi: 72, rgba: true, spacing: -20 } })
    .png()
    .toBuffer()

const back = Buffer.from(`<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}">
  <defs><linearGradient id="g" x2="0" y2="1"><stop stop-color="#7f96a3"/><stop offset=".45" stop-color="#a3b5bf"/><stop offset="1" stop-color="#cfdae0"/></linearGradient></defs>
  <rect width="100%" height="100%" fill="url(#g)"/>
</svg>`)

const layers = await Promise.all(
  hanging.map(async ({ name, width, left, top }) => ({
    input: await sharp(path(`public/products/hang/${name}.webp`)).resize({ width, height: H - top, fit: 'inside' }).png().toBuffer(),
    left,
    top
  }))
)
const out = path('public/og.jpg')
await sharp(back)
  .composite([
    ...layers,
    { input: await label('Дымок', 40, '#bf4517'), left: 64, top: 168 },
    { input: await label('Копчёное\nмясо и рыба\nна ольховой\nщепе', 68, '#14232b'), left: 64, top: 236 }
  ])
  .jpeg({ quality: 84, mozjpeg: true })
  .toFile(out)
console.log(`public/og.jpg  ${W}×${H}  ${Math.round(statSync(out).size / 1024)} КБ`)
