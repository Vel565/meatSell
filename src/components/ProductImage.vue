<script setup lang="ts">
import { computed, h, type FunctionalComponent } from 'vue'
import { Beef, Drumstick, Fish, Ham, Soup } from 'lucide-vue-next'
import { photos, photoUrl } from '@/data/photos'
import { pictureOf, type Product } from '@/data/products'

/** Фото товара, а если его нет — рендер из public/products. Нет и его — плашка со значком. Всё на весь кадр */
const props = defineProps<{ product: Product; alt: string }>()

/** Колбасы кольцом в lucide нет */
const Sausage: FunctionalComponent = () =>
  h('svg', { viewBox: '0 0 24 24', fill: 'none', stroke: 'currentColor', 'stroke-width': 2, 'stroke-linecap': 'round', 'stroke-linejoin': 'round' }, [
    h('path', { d: 'M4 6a2.5 2.5 0 0 1 5 0v4a3 3 0 0 0 6 0V6a2.5 2.5 0 0 1 5 0v4a8 8 0 0 1-16 0Z' }),
    h('path', { d: 'M6.5 3.5V2M17.5 3.5V2' })
  ])
const icons = { poultry: Drumstick, ham: Ham, sausage: Sausage, beef: Beef, fish: Fish, soup: Soup }
const icon = computed(() => props.product.icon && icons[props.product.icon])
</script>

<template>
  <img v-if="product.photo" v-soft-load :src="photoUrl(product.photo)" :alt="alt" class="object-cover" :style="{ objectPosition: photos[product.photo] }">
  <span v-else-if="icon" class="grid place-items-center bg-linear-to-b from-smoke-deep to-smoke text-salt" :role="alt ? 'img' : undefined" :aria-label="alt || undefined" :aria-hidden="alt ? undefined : true">
    <component :is="icon" class="size-2/5" stroke-width="1.5" />
  </span>
  <img v-else v-soft-load :src="pictureOf(product.id)" :alt="alt" class="object-cover">
</template>
