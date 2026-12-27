import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import { useStorage } from '@vueuse/core'
import { productOf, STEP, type ProductId } from '@/data/products'

const MAX_KG = 50

export const useCartStore = defineStore('cart', () => {
  // State
  const items = useStorage<Record<string, number>>('dymok-cart', {})
  const isOpen = ref(false)
  /** Открыли ради комментария — панель сразу ставит курсор в него */
  const focusComment = ref(false)

  // Getters
  /** Только то, что есть в ассортименте: в хранилище мог остаться снятый товар */
  const lines = computed(() =>
    Object.entries(items.value).flatMap(([id, kg]) => {
      const product = productOf(id)
      return product && kg > 0 ? [{ product, kg }] : []
    })
  )
  const count = computed(() => lines.value.length)
  /** Сумма известна, только если цена указана у каждой позиции */
  const total = computed(() =>
    count.value && lines.value.every((l) => l.product.price !== null)
      ? lines.value.reduce((sum, l) => sum + l.product.price! * l.kg, 0)
      : null
  )
  const kgOf = (id: ProductId) => items.value[id] ?? 0

  // Actions
  const setKg = (id: ProductId, kg: number) => {
    const next = { ...items.value }
    if (kg <= 0) delete next[id]
    else next[id] = Math.min(MAX_KG, kg)
    items.value = next
  }
  const add = (id: ProductId) => setKg(id, kgOf(id) + (kgOf(id) ? STEP : 1))
  const remove = (id: ProductId) => setKg(id, kgOf(id) - STEP)
  const open = (focus?: 'comment') => {
    focusComment.value = focus === 'comment'
    isOpen.value = true
  }

  return { items, isOpen, focusComment, lines, count, total, kgOf, setKg, add, remove, open }
})
