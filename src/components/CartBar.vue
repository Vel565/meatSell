<script setup lang="ts">
import { computed } from 'vue'
import { useWindowScroll, useWindowSize } from '@vueuse/core'
import ProductImage from '@/components/ProductImage.vue'
import { useCartStore } from '@/stores/cart'
import { formatAmount, formatPrice } from '@/utils/order'

const cart = useCartStore()
const { y } = useWindowScroll()
const { height } = useWindowSize()
/** На первом экране заказ открывается из шапки, а плашка закрыла бы его кнопки */
const shown = computed(() => cart.count > 0 && y.value > height.value * 0.5)
const words = new Intl.PluralRules('ru')
const label = computed(() => {
  const forms: Record<string, string> = { one: 'позиция', few: 'позиции' }
  return `${cart.count} ${forms[words.select(cart.count)] ?? 'позиций'}`
})
/** Сумма, а если цен нет — вес */
const summary = computed(() =>
  cart.total !== null
    ? `${cart.partial ? 'от ' : ''}${formatPrice(cart.total)}`
    : formatAmount(cart.lines.reduce((sum, l) => sum + (l.product.unit ? 0 : l.kg), 0))
)
</script>

<template>
  <!-- Собранный заказ всегда под рукой: что в нём и как продолжить -->
  <Transition
    enter-from-class="translate-y-[130%]"
    leave-to-class="translate-y-[130%]"
    enter-active-class="transition-transform duration-300 ease-out"
    leave-active-class="transition-transform duration-200 ease-in"
  >
    <div v-if="shown" class="pointer-events-none fixed inset-x-0 bottom-0 z-40 px-3 pb-[max(0.75rem,env(safe-area-inset-bottom))] sm:pb-5">
      <div class="pointer-events-auto mx-auto flex max-w-[34rem] items-center gap-3 rounded-full bg-ink p-2 pl-3 text-white shadow-[0_12px_32px_rgb(20_35_43/0.35)]">
        <div class="flex shrink-0 -space-x-6 max-[360px]:hidden sm:-space-x-4" aria-hidden="true">
          <ProductImage v-for="l in cart.lines.slice(-3)" :key="l.product.id" :product="l.product" alt="" class="size-11 rounded-full bg-smoke-light ring-2 ring-ink" />
        </div>
        <p class="mr-auto text-[15px] leading-tight font-semibold whitespace-nowrap">
          {{ label }}
          <span class="block font-medium text-smoke-light">{{ summary }}</span>
        </p>
        <button class="btn-primary shrink-0 max-sm:px-5" @click="cart.open()">Оформить</button>
      </div>
    </div>
  </Transition>
</template>
