/* eslint-env node */
/** yarn art [имя …] — рисует картинки продукции в public/products */
import { mkdirSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import sharp from 'sharp'
import { pictures } from './pictures.mjs'

const out = process.env.ART_OUT ?? fileURLToPath(new URL('../../public/products/', import.meta.url))
mkdirSync(`${out}/hang`, { recursive: true })
const only = process.argv.slice(2)
for (const [name, draw] of Object.entries(pictures)) {
  if (only.length && !only.includes(name)) continue
  const { art, size = 900, trim } = draw()
  const { data, info } = art.toRaw()
  let image = sharp(data, { raw: info })
  if (trim) image = sharp(await image.trim({ threshold: 4 }).png().toBuffer())
  await image
    .resize({ width: size })
    .webp({ quality: 84, alphaQuality: 90, effort: 6 })
    .toFile(`${out}/${name}.webp`)
  console.log(name)
}
