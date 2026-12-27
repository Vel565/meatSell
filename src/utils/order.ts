import { contacts } from '@/data/contacts'
import { currency, productOf, type Product } from '@/data/products'

export type Delivery = 'pickup' | 'courier'

export interface OrderDraft {
  items: Record<string, number>
  /** Сумма позиций, у которых есть цена, и все ли в неё вошли */
  total: number | null
  partial: boolean
  name: string
  day: string
  delivery: Delivery
  comment: string
}

/** «1,5 кг» или «2 шт.» */
export const formatAmount = (n: number, unit?: Product['unit']) => `${n.toLocaleString('ru-RU')} ${unit ? 'шт.' : 'кг'}`
export const formatPrice = (n: number) => `${Math.round(n).toLocaleString('ru-RU')}\u00a0${currency}`

/** Текст заказа, который покупатель отправляет в мессенджер */
export function orderText({ items, total, partial, name, day, delivery, comment }: OrderDraft): string {
  const lines = Object.entries(items).map(([id, n]) => {
    const product = productOf(id)
    const line = `• ${product?.name ?? id}: ${formatAmount(n, product?.unit)}`
    if (!product) return line
    return product.price === null ? `${line}, цену подскажите` : `${line} × ${formatPrice(product.price)} = ${formatPrice(product.price * n)}`
  })
  return [
    ...(lines.length ? ['Здравствуйте! Хочу заказать:', ...lines] : ['Здравствуйте! Хочу сделать заказ.']),
    ...(total === null ? [] : ['', partial ? `Примерно от ${formatPrice(total)}, не у всех позиций есть цена` : `Примерно ${formatPrice(total)}`]),
    '',
    `Когда: ${day}`,
    delivery === 'pickup' ? 'Заберу самостоятельно' : 'Пришлю курьера',
    ...(name.trim() ? [`Имя: ${name.trim()}`] : []),
    ...(comment.trim() ? [`Комментарий: ${comment.trim()}`] : [])
  ].join('\n')
}

/** Вопрос без заказа: о наличии или о том, чего нет в списке */
export const questionText = (question: string, name: string) =>
  [`Здравствуйте! ${question.trim()}`, ...(name.trim() ? ['', `Имя: ${name.trim()}`] : [])].join('\n')

export const whatsappUrl = (text: string) =>
  `https://wa.me/${contacts.whatsapp.replace(/\D/g, '')}?text=${encodeURIComponent(text)}`
export const telegramUrl = (text: string) =>
  `https://t.me/${contacts.telegram.replace(/^@/, '')}?text=${encodeURIComponent(text)}`
export const phoneUrl = () => `tel:${contacts.phone.replace(/[^\d+]/g, '')}`
