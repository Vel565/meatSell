/** Фото продукции из public/photos. Новые добавляет команда yarn photos <папка> */
export const photos = {
  'rulet-svinoy': '50% 50%',
  kurica: '50% 40%',
  'kolbasa-chernaya': '50% 72%',
  karbonat: '50% 50%',
  'file-na-shpazhkah': '50% 60%',
  kolbasa: '50% 40%',
  'grudinka-shpagat': '50% 60%',
  kolbaski: '50% 60%',
  grudinka: '50% 32%',
  'kolbasa-svetlaya': '50% 32%',
  'grudinka-derevo': '50% 60%'
}
/** Значение в photos — какая часть кадра остаётся при обрезке (object-position) */
export type PhotoName = keyof typeof photos

export const photoNames = Object.keys(photos) as PhotoName[]
export const photoUrl = (name: PhotoName) => `${import.meta.env.BASE_URL}photos/${name}.webp`
