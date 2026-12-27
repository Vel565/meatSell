<script setup lang="ts">
import { computed } from 'vue'
import { Minus, Plus, Trash2 } from 'lucide-vue-next'
import { stepOf, type Product } from '@/data/products'
import { useCartStore } from '@/stores/cart'
import { formatAmount } from '@/utils/order'

const props = defineProps<{ product: Product; /** Светлый — на тёмной карточке */ light?: boolean }>()
const cart = useCartStore()
const kg = computed(() => cart.kgOf(props.product.id))
/** Следующее нажатие на «меньше» уберёт товар из заказа */
const isLast = computed(() => kg.value <= stepOf(props.product))
</script>

<template>
  <div class="flex h-12 items-center justify-between rounded-full" :class="light ? 'bg-white text-ink' : 'bg-ink text-white'" role="group" :aria-label="`Количество: ${product.name}`">
    <button
      class="grid size-12 shrink-0 cursor-pointer place-items-center rounded-full transition-colors"
      :class="light ? 'hover:bg-smoke-light' : 'hover:bg-ink-soft'"
      :aria-label="isLast ? 'Убрать из заказа' : 'Меньше'"
      @click="cart.remove(product.id)"
    >
      <component :is="isLast ? Trash2 : Minus" class="size-5" />
    </button>
    <span class="text-center font-semibold whitespace-nowrap tabular-nums" aria-live="polite">{{ formatAmount(kg, product.unit) }}</span>
    <button class="grid size-12 shrink-0 cursor-pointer place-items-center rounded-full transition-colors" :class="light ? 'hover:bg-smoke-light' : 'hover:bg-ink-soft'" aria-label="Больше" @click="cart.add(product.id)">
      <Plus class="size-5" />
    </button>
  </div>
</template>
