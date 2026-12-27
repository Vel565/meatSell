/* eslint-env node */
/** yarn photos <папка> — сжимает фото из папки в public/photos: WebP, не больше 800×800, пропорции сохраняются */
import { mkdirSync, readdirSync, statSync } from 'node:fs'
import { join, parse } from 'node:path'
import { fileURLToPath } from 'node:url'
import sharp from 'sharp'

const SIZE = 800
const QUALITY = 76

const from = process.argv[2]
if (!from) {
  console.error('Укажите папку с фото: yarn photos C:/путь/к/фото')
  process.exit(1)
}
const out = fileURLToPath(new URL('../public/photos/', import.meta.url))
mkdirSync(out, { recursive: true })

const kb = (file) => Math.round(statSync(file).size / 1024)
for (const file of readdirSync(from).filter((f) => /\.(jpe?g|png|webp)$/i.test(f))) {
  const source = join(from, file)
  const target = join(out, `${parse(file).name}.webp`)
  const { width, height } = await sharp(source)
    .rotate() // поворот из EXIF: метаданные в WebP не попадают
    .resize({ width: SIZE, height: SIZE, fit: 'inside', withoutEnlargement: true })
    .webp({ quality: QUALITY, effort: 6, smartSubsample: true })
    .toFile(target)
  console.log(`${file} → ${parse(target).base}  ${width}×${height}  ${kb(source)} → ${kb(target)} КБ`)
}
