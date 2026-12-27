<script setup lang="ts">
import { computed } from 'vue'
import { useNow } from '@vueuse/core'
import { Bike, MapPin, Phone, ShoppingBag } from 'lucide-vue-next'
import { contacts } from '@/data/contacts'
import { useCartStore } from '@/stores/cart'
import { phoneUrl } from '@/utils/order'
import { dateKey, formatDay, nextSaleDays } from '@/utils/schedule'

const cart = useCartStore()
const now = useNow({ interval: 60_000 })
const days = computed(() => nextSaleDays(now.value).map((d) => ({ key: dateKey(d), text: formatDay(d), today: dateKey(d) === dateKey(now.value) })))

/** Пока точного адреса нет, говорим, где его узнают */
const place = contacts.address ? `${contacts.city}, ${contacts.address}` : `${contacts.city}. Точный адрес пришлём в WhatsApp`

const ways = [
  { icon: ShoppingBag, title: 'Самовывоз', text: 'Приезжайте в день продажи, заказ будет собран.' },
  { icon: Bike, title: 'Ваш курьер', text: 'Закажите курьера в удобной службе и отправьте к нам, мы передадим пакет.' }
]
</script>

<template>
  <section id="pickup" class="bg-smoke">
    <div class="wrap grid gap-x-16 gap-y-12 py-16 lg:grid-cols-[1.1fr_1fr] lg:py-24">
      <div>
        <h2 v-reveal class="title">Как забрать</h2>
        <ul class="mt-8 grid gap-8">
          <li v-for="w in ways" :key="w.title" v-reveal class="flex gap-5">
            <span class="grid size-14 shrink-0 place-items-center rounded-2xl bg-ink text-white"><component :is="w.icon" class="size-7" aria-hidden="true" /></span>
            <div>
              <h3 class="font-display text-[1.65rem] leading-tight">{{ w.title }}</h3>
              <p class="mt-1 max-w-[44ch] text-lg leading-snug">{{ w.text }}</p>
            </div>
          </li>
        </ul>
        <div v-reveal class="mt-10 grid gap-3 text-lg font-semibold">
          <p class="flex items-start gap-3">
            <MapPin class="mt-0.5 size-6 shrink-0" aria-hidden="true" />
            <a v-if="contacts.mapUrl" :href="contacts.mapUrl" target="_blank" rel="noopener" class="underline underline-offset-4">{{ place }}</a>
            <span v-else>{{ place }}</span>
          </p>
          <p v-if="contacts.phone" class="flex items-center gap-3">
            <Phone class="size-6 shrink-0" aria-hidden="true" />
            <a :href="phoneUrl()" class="underline underline-offset-4">{{ contacts.phone }}</a>
          </p>
        </div>
      </div>

      <div v-reveal class="self-start rounded-3xl bg-salt p-6 sm:p-9">
        <h3 class="font-display text-[1.65rem] leading-tight">Ближайшие дни продажи</h3>
        <p v-if="contacts.hours" class="mt-1 text-lg text-ink-soft">Выдаём {{ contacts.hours }}</p>
        <ul class="my-6 divide-y divide-smoke-light">
          <li v-for="d in days" :key="d.key" class="flex items-baseline justify-between gap-4 py-3.5 text-lg first-letter:uppercase">
            <span class="font-semibold first-letter:uppercase">{{ d.text }}</span>
            <span v-if="d.today" class="font-bold text-alder">сегодня</span>
          </li>
        </ul>
        <button class="btn-primary w-full" @click="cart.open()">{{ cart.count ? 'Оформить заказ' : 'Открыть заказ' }}</button>
      </div>
    </div>
  </section>
</template>
