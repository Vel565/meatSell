<script setup lang="ts">
import { computed, nextTick, ref, watch } from 'vue'
import { useClipboard, useNow, useStorage } from '@vueuse/core'
import { Check, Copy, MessageCircle, Phone, RotateCcw, Send, X } from 'lucide-vue-next'
import KgStepper from '@/components/KgStepper.vue'
import ProductImage from '@/components/ProductImage.vue'
import { contacts } from '@/data/contacts'
import { useCartStore } from '@/stores/cart'
import { formatAmount, formatPrice, orderText, phoneUrl, questionText, telegramUrl, whatsappUrl, type Delivery } from '@/utils/order'
import { dateKey, formatDay, nextSaleDays, shortDay } from '@/utils/schedule'

const cart = useCartStore()
const dialog = ref<HTMLDialogElement | null>(null)
const questionField = ref<HTMLTextAreaElement | null>(null)

const name = useStorage('dymok-name', '')
const delivery = ref<Delivery>('pickup')
const comment = ref('')

const now = useNow({ interval: 60_000 })
const days = computed(() => nextSaleDays(now.value).map((d) => ({ key: dateKey(d), text: formatDay(d), ...shortDay(d, now.value) })))
const dayKey = ref(days.value[0].key)
// Вкладка могла простоять открытой до следующей недели
watch(days, (list) => {
  if (!list.some((d) => d.key === dayKey.value)) dayKey.value = list[0].key
})

const asking = computed(() => cart.mode === 'question')
const text = computed(() =>
  asking.value
    ? questionText(cart.question, name.value)
    : orderText({
        items: Object.fromEntries(cart.lines.map((l) => [l.product.id, l.kg])),
        total: cart.total,
        partial: cart.partial,
        name: name.value,
        day: days.value.find((d) => d.key === dayKey.value)?.text ?? '',
        delivery: delivery.value,
        comment: comment.value
      })
)
const hasMessenger = !!(contacts.whatsapp || contacts.telegram)
/** Можно заказать и то, чего нет в списке, одним комментарием */
const ready = computed(() => (asking.value ? !!cart.question.trim() : cart.count > 0 || !!comment.value.trim()))
/** Слово для кнопок и подсказок: «заказ» или «вопрос» */
const subject = computed(() => (asking.value ? 'вопрос' : 'заказ'))

const { copy, copied } = useClipboard({ copiedDuring: 2500, legacy: true })
function onSend() {
  if (!asking.value) cart.markSent()
}
async function onCopy() {
  await copy(text.value)
  onSend()
}

watch(
  () => cart.isOpen,
  async (open) => {
    document.documentElement.style.overflow = open ? 'hidden' : ''
    if (!open) return dialog.value?.close()
    dialog.value?.showModal()
    await nextTick()
    if (asking.value) questionField.value?.focus()
  }
)
/** Нажатие мимо панели: событие приходит на сам dialog */
function onBackdrop(e: MouseEvent) {
  if (e.target === dialog.value) cart.isOpen = false
}
</script>

<template>
  <dialog
    ref="dialog"
    class="drawer m-0 ml-auto h-dvh max-h-none w-full max-w-[30rem] bg-salt text-ink"
    aria-labelledby="cart-title"
    @close="cart.isOpen = false"
    @click="onBackdrop"
  >
    <div class="flex h-full flex-col">
      <header class="flex items-center justify-between py-4 pr-3 pl-5 sm:pl-7">
        <h2 id="cart-title" class="font-display text-2xl">{{ asking ? 'Ваш вопрос' : 'Ваш заказ' }}</h2>
        <button class="grid size-12 cursor-pointer place-items-center rounded-full hover:bg-smoke-light" aria-label="Закрыть" @click="cart.isOpen = false"><X class="size-6" /></button>
      </header>

      <div class="min-h-0 flex-1 overflow-y-auto overscroll-contain px-5 pb-6 sm:px-7">
        <div v-if="asking">
          <label for="order-question" class="mb-2 block font-semibold">Что хотите узнать</label>
          <textarea id="order-question" ref="questionField" v-model="cart.question" rows="4" class="input-base" placeholder="Какие колбасы есть на этой неделе?" />
          <button v-if="cart.count" type="button" class="mt-3 min-h-11 cursor-pointer font-semibold underline underline-offset-4" @click="cart.open()">Вернуться к заказу</button>
        </div>
        <div v-if="!asking && cart.count && cart.sent" class="mb-3 rounded-2xl bg-smoke-light p-4" role="status">
          <p class="leading-snug">Уже отправили этот заказ? Очистите корзину, а потом сможете повторить его одной кнопкой.</p>
          <button type="button" class="btn mt-3 bg-white" @click="cart.clear()">Очистить корзину</button>
        </div>
        <ul v-if="!asking && cart.count" class="grid gap-3">
          <li v-for="l in cart.lines" :key="l.product.id" class="flex items-center gap-3 rounded-2xl bg-white p-2.5">
            <ProductImage :product="l.product" alt="" class="size-16 shrink-0 rounded-xl bg-smoke-light" />
            <p class="mr-auto min-w-0 leading-tight font-semibold">
              {{ l.product.name }}
              <span v-if="l.product.price !== null" class="mt-1 block font-medium text-ink-soft">{{ formatPrice(l.product.price * l.kg) }}</span>
            </p>
            <KgStepper :product="l.product" class="w-[9.5rem] shrink-0" />
          </li>
        </ul>
        <div v-else-if="!asking" class="rounded-3xl bg-smoke-light p-6">
          <p class="text-lg leading-snug">Пока пусто. Выберите продукцию или напишите ниже, что ищете.</p>
          <a href="#catalog" class="btn-ink mt-4" @click="cart.isOpen = false">К ассортименту</a>
          <div v-if="cart.lastLines.length" class="mt-5 border-t border-smoke pt-5">
            <h3 class="font-semibold">Прошлый заказ</h3>
            <ul class="mt-1 leading-snug text-ink-soft">
              <li v-for="l in cart.lastLines" :key="l.product.id">{{ l.product.name }}, {{ formatAmount(l.kg, l.product.unit) }}</li>
            </ul>
            <button type="button" class="btn mt-3 bg-white" @click="cart.repeat()"><RotateCcw class="size-5" aria-hidden="true" /> Повторить</button>
          </div>
        </div>

        <form class="mt-6 grid gap-5" @submit.prevent>
          <fieldset v-if="!asking">
            <legend class="mb-2 font-semibold">Когда заберёте</legend>
            <div class="grid grid-cols-3 gap-2">
              <label v-for="d in days" :key="d.key" class="choice" :title="d.text">
                <input v-model="dayKey" type="radio" name="day" :value="d.key" class="sr-only">
                <span class="block text-[15px] first-letter:uppercase sm:text-base">{{ d.name }}</span>
                <span class="text-[15px] font-medium opacity-75">{{ d.date }}</span>
              </label>
            </div>
          </fieldset>
          <fieldset v-if="!asking">
            <legend class="mb-2 font-semibold">Как заберёте</legend>
            <div class="grid grid-cols-2 gap-2">
              <label class="choice"><input v-model="delivery" type="radio" name="delivery" value="pickup" class="sr-only">Самовывоз</label>
              <label class="choice"><input v-model="delivery" type="radio" name="delivery" value="courier" class="sr-only">Мой курьер</label>
            </div>
          </fieldset>
          <div>
            <label for="order-name" class="mb-2 block font-semibold">Ваше имя <span class="font-normal text-ink-soft">(по желанию)</span></label>
            <input id="order-name" v-model="name" autocomplete="given-name" class="input-base">
          </div>
          <div v-if="!asking">
            <label for="order-comment" class="mb-2 block font-semibold">Комментарий <span class="font-normal text-ink-soft">(по желанию)</span></label>
            <textarea id="order-comment" v-model="comment" rows="2" class="input-base" placeholder="Пожелания к заказу" />
          </div>
        </form>
      </div>

      <footer class="grid gap-3 border-t border-smoke-light px-5 pt-4 pb-[max(1.25rem,env(safe-area-inset-bottom))] sm:px-7">
        <div v-if="!asking && cart.total !== null">
          <p class="flex justify-between text-lg font-bold"><span>Примерно</span><span>{{ cart.partial ? 'от ' : '' }}{{ formatPrice(cart.total) }}</span></p>
          <p v-if="cart.partial" class="text-sm text-ink-soft">Не у всех позиций есть цена, остальное посчитаем в ответ.</p>
        </div>
        <template v-if="ready">
          <a v-if="contacts.whatsapp" :href="whatsappUrl(text)" target="_blank" rel="noopener" class="btn-primary" @click="onSend"><MessageCircle class="size-5" /> Отправить в WhatsApp</a>
          <a v-if="contacts.telegram" :href="telegramUrl(text)" target="_blank" rel="noopener" :class="contacts.whatsapp ? 'btn-ink' : 'btn-primary'" @click="onSend"><Send class="size-5" /> Отправить в Telegram</a>
        </template>
        <button v-if="!hasMessenger || !ready" type="button" class="btn-primary" :disabled="!ready" @click="onCopy">
          <component :is="copied ? Check : Copy" class="size-5" /> {{ hasMessenger ? `Отправить ${subject}` : copied ? 'Скопировано' : `Скопировать ${subject}` }}
        </button>
        <a v-if="contacts.phone" :href="phoneUrl()" class="btn bg-smoke-light"><Phone class="size-5" /> {{ contacts.phone }}</a>
        <p class="text-sm leading-snug text-ink-soft">
          {{ !hasMessenger ? `Скопируйте ${subject} и отправьте его нам в сообщении.` : asking ? 'Откроется чат с готовым текстом вопроса.' : 'Откроется чат с готовым текстом заказа. Наличие и точный вес подтвердим в ответ.' }}
        </p>
      </footer>
    </div>
  </dialog>
</template>

<style scoped>
@reference '../index.css';

.choice {
  @apply flex min-h-12 cursor-pointer flex-col items-center justify-center rounded-xl border border-smoke-deep bg-white px-1 py-2 text-center font-semibold transition-colors has-checked:border-ink has-checked:bg-ink has-checked:text-white has-focus-visible:ring-3 has-focus-visible:ring-alder;
}
</style>
