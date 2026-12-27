# Дымок

Сайт коптильни «Дымок»: ассортимент, рассказ о копчении и сбор заказа на выходные.

Стек: Vue 3 (Composition API) + Vite + TypeScript + Tailwind CSS v4, Pinia, VueUse, lucide-vue-next.

## Запуск

```sh
yarn          # установка зависимостей
yarn dev      # дев-сервер на http://localhost:5174
yarn build    # type-check + сборка в dist
yarn lint     # eslint
yarn photos <папка>  # сжать фото в public/photos: WebP до 800×800
```

## Что заполнить перед публикацией

- `src/data/contacts.ts`: телефон, WhatsApp, Telegram, адрес, часы. Пустые поля сайт не показывает. Пока нет ни WhatsApp, ни Telegram, заказ можно только скопировать.
- `src/data/products.ts`: цены за кг (`price`), описания, валюта (`currency`), шаг заказа (`STEP`). Если цена `null`, на карточке стоит «Цену подскажем». Сумма заказа появляется, когда цены есть у всех выбранных позиций.

## Структура

```
src/
  data/          # товары, фото и контакты
  stores/        # pinia: cart — состав заказа, хранится в localStorage
  composables/   # useSmoke — дым (WebGL-шейдер), useSwing — маятники, useActiveSection — подсветка меню
  components/    # разделы страницы, карточка товара, панель заказа
  utils/         # schedule — дни продажи, order — текст заказа и ссылки в мессенджеры
  styles/        # motion.css — анимации, отключаются при «уменьшить движение»
scripts/photos.mjs # сжимает фото для сайта
scripts/blender/ # рендеры продукции: kit — материалы, шпагат, свет; meats — продукты; render и webp — запуск
scripts/art/     # прежние рисунки, на сайте не используются
public/photos/   # фото продукции: карточки и стена в GallerySection
public/products/ # рендеры для карточек без фото; hang/ — подвешенные продукты для сцен
```

## Фото вместо рендеров

1. Назовите файлы латиницей (`forel.jpg`) и сожмите: `yarn photos C:/путь/к/папке`.
2. Добавьте имя в `src/data/photos.ts`: фото появится на стене в блоке «Вот что получается к выходным».
3. Чтобы фото встало на карточку, укажите его имя в поле `photo` товара в `src/data/products.ts`. Без `photo` карточка показывает рендер.

## Рендеры

Нужен Blender 5.3. Рендеры собираются в отдельной сцене «Dymok», остальное в файле не меняется.

```sh
blender -b --factory-startup --python scripts/blender/render.py -- C:/папка forel,hang/rulet
node scripts/blender/webp.mjs C:/папка
```

## 3D на сайте

3D отложено. Первый экран (`HeroSection.vue`) и «Неделя коптильни» (`WeekSection.vue`) используют картинки из `public/products/hang/`, их можно заменить 3D-сценой, не меняя остальной сайт.
