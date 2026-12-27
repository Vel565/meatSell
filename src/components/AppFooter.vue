<script setup lang="ts">
import BrandLogo from '@/components/BrandLogo.vue'
import { contacts } from '@/data/contacts'
import { phoneUrl } from '@/utils/order'

const year = new Date().getFullYear()
</script>

<template>
  <footer class="bg-ink text-white">
    <div class="wrap flex flex-wrap items-end justify-between gap-x-12 gap-y-6 pt-12 pb-28">
      <div>
        <BrandLogo />
        <p class="mt-3 max-w-[40ch] leading-snug text-smoke-light">Копчёное мясо и рыба. Готовим с понедельника по четверг, продаём с пятницы по воскресенье.</p>
      </div>
      <div class="grid gap-1 text-smoke-light">
        <a v-if="contacts.phone" :href="phoneUrl()" class="font-semibold text-white">{{ contacts.phone }}</a>
        <span>{{ [contacts.city, contacts.address].filter(Boolean).join(', ') }}</span>
        <span>© {{ year }} «Дымок»</span>
      </div>
    </div>
  </footer>
</template>
