import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import { useStorage } from '@vueuse/core'
import { productOf, stepOf, type ProductId } from '@/data/products'

const MAX_KG = 50

export const useCartStore = defineStore('cart', () => {
  // State
  const items = useStorage<Record<string, number>>('dymok-cart', {})
  /** Последний отправленный заказ — чтобы повторить его одной кнопкой */
  const last = useStorage<Record<string, number>>('dymok-last', {})
  /** Этот заказ уже отправляли, и с тех пор он не менялся */
  const sent = useStorage('dymok-sent', false)
  const isOpen = ref(false)
  /** Панель открывают, чтобы оформить заказ или просто спросить */
  const mode = ref<'order' | 'question'>('order')
  const question = ref('')
  /** Вопрос, который подставили мы: его можно заменить, а написанное покупателем — нет */
  let suggested = ''

  // Getters
  /** Только то, что можно заказать: в хранилище мог остаться снятый или закончившийся товар */
  const linesOf = (order: Record<string, number>) =>
    Object.entries(order).flatMap(([id, kg]) => {
      const product = productOf(id)
      return product && product.stock !== 'out' && kg > 0 ? [{ product, kg }] : []
    })
  const lines = computed(() => linesOf(items.value))
  /** Что из прошлого заказа можно повторить сейчас */
  const lastLines = computed(() => linesOf(last.value))
  const count = computed(() => lines.value.length)
  /** Сумма позиций, у которых есть цена. null — цен нет ни у одной */
  const total = computed(() =>
    lines.value.some((l) => l.product.price !== null)
      ? lines.value.reduce((sum, l) => sum + (l.product.price ?? 0) * l.kg, 0)
      : null
  )
  /** В сумму вошло не всё: у части позиций цены нет */
  const partial = computed(() => lines.value.some((l) => l.product.price === null))
  /** Сколько в заказе: килограммы, а для поштучных товаров — штуки */
  const kgOf = (id: ProductId) => lines.value.find((l) => l.product.id === id)?.kg ?? 0

  // Actions
  const setKg = (id: ProductId, kg: number) => {
    const next = { ...items.value }
    if (kg <= 0) delete next[id]
    else next[id] = Math.min(MAX_KG, kg)
    items.value = next
    sent.value = false
  }
  const add = (id: ProductId) => setKg(id, kgOf(id) + (kgOf(id) ? stepOf(productOf(id)!) : 1))
  const remove = (id: ProductId) => setKg(id, kgOf(id) - stepOf(productOf(id)!))
  const toItems = (list: typeof lines.value) => Object.fromEntries(list.map((l) => [l.product.id, l.kg]))
  /** Покупатель перешёл в мессенджер. Заказ не чистим: он мог вернуться, не отправив */
  const markSent = () => {
    if (!count.value) return
    last.value = toItems(lines.value)
    sent.value = true
  }
  const clear = () => {
    items.value = {}
    sent.value = false
  }
  const repeat = () => {
    items.value = toItems(lastLines.value)
    sent.value = false
  }
  const open = () => {
    mode.value = 'order'
    isOpen.value = true
  }
  const ask = (text = '') => {
    if (!question.value.trim() || question.value === suggested) question.value = suggested = text
    mode.value = 'question'
    isOpen.value = true
  }

  return { items, sent, isOpen, mode, question, lines, lastLines, count, total, partial, kgOf, setKg, add, remove, markSent, clear, repeat, open, ask }
})
