/** Неделя коптильни: пн–чт солим и коптим, пт–вс продаём */
export const SALE_DAYS = [5, 6, 0]
export const WEEK = ['Пн', 'Вт', 'Ср', 'Чт', 'Пт', 'Сб', 'Вс']

export const isSaleDay = (d: Date) => SALE_DAYS.includes(d.getDay())
/** Понедельник — 0, воскресенье — 6 */
export const weekIndex = (d: Date) => (d.getDay() + 6) % 7

const addDays = (d: Date, n: number) => new Date(d.getFullYear(), d.getMonth(), d.getDate() + n)

/** Ближайшие дни продажи, начиная с сегодняшнего */
export function nextSaleDays(from: Date, count = 3): Date[] {
  const days: Date[] = []
  for (let i = 0; days.length < count; i++) {
    const d = addDays(from, i)
    if (isSaleDay(d)) days.push(d)
  }
  return days
}

/** Местная дата вида 2026-12-27 — toISOString сдвинул бы её по UTC */
export const dateKey = (d: Date) =>
  [d.getFullYear(), d.getMonth() + 1, d.getDate()].map((n) => String(n).padStart(2, '0')).join('-')

export const formatDay = (d: Date) =>
  d.toLocaleDateString('ru-RU', { weekday: 'long', day: 'numeric', month: 'long' })

/** Короткая подпись для кнопки выбора: «сегодня» или «пт», и число */
export const shortDay = (d: Date, now: Date) => ({
  name: dateKey(d) === dateKey(now) ? 'Сегодня' : d.toLocaleDateString('ru-RU', { weekday: 'long' }),
  date: d.toLocaleDateString('ru-RU', { day: 'numeric', month: 'short' }).replace('.', '')
})

/** Что происходит в коптильне сегодня — строка на первом экране */
export function statusOf(d: Date): { selling: boolean; text: string } {
  const name = d.toLocaleDateString('ru-RU', { weekday: 'long' })
  if (isSaleDay(d)) return { selling: true, text: `Сегодня ${name}, продаём` }
  return { selling: false, text: `Сегодня ${name}, солим и коптим. Продажа с пятницы` }
}
