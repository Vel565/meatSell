<script setup lang="ts">
import { photos, photoUrl } from '@/data/photos'
import { pictureOf, type Product } from '@/data/products'

/** Фото товара, а если его нет — рендер из public/products. Оба на весь кадр */
defineProps<{ product: Product }>()
</script>

<template>
  <img v-if="product.photo" :src="photoUrl(product.photo)" class="object-cover" :style="{ objectPosition: photos[product.photo] }">
  <img v-else :src="pictureOf(product.id)" class="object-cover">
</template>
