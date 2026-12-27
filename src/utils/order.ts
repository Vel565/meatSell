import { contacts } from '@/data/contacts'
import { currency, productOf } from '@/data/products'

export type Delivery = 'pickup' | 'courier'

export interface OrderDraft {
  items: Record<string, number>
  name: string
  day: string
  delivery: Delivery
  comment: string
}

export const formatKg = (n: number) => `${n.toLocaleString('ru-RU')} кг`
export const formatPrice = (n: number) => `${Math.round(n).toLocaleString('ru-RU')} ${currency}`

/** Текст заказа, который покупатель отправляет в мессенджер */
export function orderText({ items, name, day, delivery, comment }: OrderDraft): string {
  const lines = Object.entries(items).map(([id, kg]) => `• ${productOf(id)?.name ?? id}: ${formatKg(kg)}`)
  return [
    'Здравствуйте! Хочу заказать:',
    ...lines,
    '',
    `Когда: ${day}`,
    delivery === 'pickup' ? 'Заберу самостоятельно' : 'Пришлю курьера',
    ...(name.trim() ? [`Имя: ${name.trim()}`] : []),
    ...(comment.trim() ? [`Комментарий: ${comment.trim()}`] : [])
  ].join('\n')
}

export const whatsappUrl = (text: string) =>
  `https://wa.me/${contacts.whatsapp.replace(/\D/g, '')}?text=${encodeURIComponent(text)}`
export const telegramUrl = (text: string) =>
  `https://t.me/${contacts.telegram.replace(/^@/, '')}?text=${encodeURIComponent(text)}`
export const phoneUrl = () => `tel:${contacts.phone.replace(/[^\d+]/g, '')}`
