<script setup lang="ts">
import { computed } from 'vue'
import type { Product } from '@/data/products'

/** Метки на снимке: хит и наличие на этой неделе. Не указаны у товара — ничего не показываем */
const props = defineProps<{ product: Product }>()
const stock = computed(() => {
  const labels = { in: 'Есть на этой неделе', few: 'Осталось мало', out: 'Закончилось' }
  return props.product.stock && labels[props.product.stock]
})
</script>

<template>
  <p v-if="product.hit || stock" class="flex flex-wrap gap-1.5 text-sm font-semibold">
    <span v-if="product.hit" class="rounded-full bg-gold px-3 py-1 text-ink">Хит</span>
    <span v-if="stock" class="rounded-full px-3 py-1" :class="product.stock === 'few' ? 'bg-alder text-white' : product.stock === 'out' ? 'bg-ink text-white' : 'bg-salt text-ink'">{{ stock }}</span>
  </p>
</template>
