/* eslint-env node */
// Сжимает рендеры в public/products: node scripts/blender/webp.mjs <папка с PNG>
import { existsSync, readdirSync } from 'node:fs'
import { join } from 'node:path'
import { fileURLToPath } from 'node:url'
import sharp from 'sharp'

const from = process.argv[2]
const to = fileURLToPath(new URL('../../public/products/', import.meta.url))
for (const dir of ['', 'hang']) {
  if (!existsSync(join(from, dir))) continue
  for (const file of readdirSync(join(from, dir)).filter((f) => f.endsWith('.png'))) {
    const image = sharp(join(from, dir, file))
    if (!dir) image.resize(1000)
    const info = await image.webp({ quality: dir ? 82 : 80, alphaQuality: 90, effort: 6 }).toFile(join(to, dir, file.replace('.png', '.webp')))
    console.log(join(dir, file), info.width, info.height, `${Math.round(info.size / 1024)} КБ`)
  }
}
