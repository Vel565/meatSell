<script setup lang="ts">
import DriftWall from '@/components/DriftWall.vue'
import { photoNames, photos, photoUrl } from '@/data/photos'
import { useCartStore } from '@/stores/cart'

const cart = useCartStore()
const tiles = photoNames.map((name) => ({ src: photoUrl(name), position: photos[name] }))
</script>

<template>
  <section class="relative isolate flex min-h-[43rem] flex-col justify-end overflow-hidden bg-ink text-white lg:min-h-[46rem] lg:justify-center">
    <DriftWall v-reveal.fade :tiles="tiles" class="absolute inset-0 -z-20" />
    <div class="shade pointer-events-none absolute inset-0 -z-10" />
    <!-- Курсор проходит сквозь текст к стене, нажимаются только кнопки -->
    <div class="wrap pointer-events-none py-12 lg:py-24">
      <div class="lg:max-w-[30rem]">
        <h2 v-reveal class="title">Вот что получается к выходным</h2>
        <p v-reveal class="mt-4 max-w-[38ch] text-lg leading-snug lg:text-xl">
          На фото наша продукция. Что из этого есть на ближайшие выходные, подскажем в ответ на сообщение.
        </p>
        <div v-reveal class="mt-7 flex flex-wrap gap-3">
          <a href="#catalog" class="btn-primary pointer-events-auto">Собрать заказ</a>
          <button class="btn pointer-events-auto bg-white text-ink hover:bg-smoke-light" @click="cart.ask('Что есть в наличии на ближайшие выходные?')">Спросить о наличии</button>
        </div>
      </div>
    </div>
  </section>
</template>

<style scoped>
/* Под текстом стена уходит в темноту, по краям растворяется в фоне */
.shade {
  background:
    linear-gradient(0deg, var(--ink) 40%, rgb(20 35 43 / 0.78) 52%, transparent 66%),
    linear-gradient(180deg, var(--ink), transparent 14%);
}
@media (min-width: 1024px) {
  .shade {
    background:
      linear-gradient(90deg, var(--ink) 22%, rgb(20 35 43 / 0.8) 42%, transparent 66%),
      linear-gradient(180deg, var(--ink), transparent 18% 82%, var(--ink));
  }
}
</style>
