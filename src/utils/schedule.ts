import { daysOff, LAST_ORDER_HOUR } from '@/data/schedule'

/** Неделя коптильни: пн–чт солим и коптим, пт–вс продаём */
export const SALE_DAYS = [5, 6, 0]
export const WEEK = ['Пн', 'Вт', 'Ср', 'Чт', 'Пт', 'Сб', 'Вс']

const isDayOff = (d: Date) => daysOff.some((off) => off === dateKey(d) || off === dateKey(d).slice(5))
export const isSaleDay = (d: Date) => SALE_DAYS.includes(d.getDay()) && !isDayOff(d)
/** Сегодня продаём, и заказ на сегодня ещё можно успеть оформить */
const isOpenNow = (now: Date) => isSaleDay(now) && now.getHours() < LAST_ORDER_HOUR
/** Понедельник — 0, воскресенье — 6 */
export const weekIndex = (d: Date) => (d.getDay() + 6) % 7

const addDays = (d: Date, n: number) => new Date(d.getFullYear(), d.getMonth(), d.getDate() + n)

/** Ближайшие дни продажи. Сегодняшний — только пока принимаем заказы на сегодня */
export function nextSaleDays(from: Date, count = 3): Date[] {
  const days: Date[] = []
  for (let i = isOpenNow(from) ? 0 : 1; days.length < count; i++) {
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
  if (isOpenNow(d)) return { selling: true, text: `Сегодня ${name}, продаём` }
  const next = `Продажа ${whenNext(d)}`
  if (isSaleDay(d)) return { selling: false, text: `На сегодня всё. ${next}` }
  if (isDayOff(d)) return { selling: false, text: `Сегодня выходной. ${next}` }
  return { selling: false, text: `Сегодня ${name}, солим и коптим. ${next}` }
}

const FROM_DAY = ['воскресенья', 'понедельника', 'вторника', 'среды', 'четверга', 'пятницы', 'субботы']
/** «завтра», «с пятницы», а если до продажи неделя и больше — «с 8 января» */
function whenNext(now: Date): string {
  const [next] = nextSaleDays(now, 1)
  if (dateKey(next) === dateKey(addDays(now, 1))) return 'завтра'
  if (next < addDays(now, 7)) return `с ${FROM_DAY[next.getDay()]}`
  return `с ${next.toLocaleDateString('ru-RU', { day: 'numeric', month: 'long' })}`
}
