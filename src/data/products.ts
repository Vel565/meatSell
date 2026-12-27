import type { PhotoName } from '@/data/photos'

export type ProductId =
  | 'rulet-svinoy'
  | 'rulet-kuriny'
  | 'kurica'
  | 'file-na-shpazhkah'
  | 'korejka'
  | 'karbonat'
  | 'grudinka'
  | 'kolbasa'
  | 'svinina'
  | 'govyadina'
  | 'forel'

export interface Product {
  id: ProductId
  name: string
  text: string
  /** Цена за кг в currency. null — на карточке «Цену подскажем» */
  price: number | null
  /** Фото из public/photos. Без него на карточке рисунок из public/products */
  photo?: PhotoName
}

/** Знак валюты после цены */
export const currency = '₽'
/** Шаг заказа, кг */
export const STEP = 0.5

export const products: Product[] = [
  {
    id: 'rulet-svinoy',
    name: 'Рулет свиной',
    text: 'Скручен и перевязан шпагатом, на срезе видна спираль мяса и сала.',
    price: null,
    photo: 'rulet-svinoy'
  },
  {
    id: 'rulet-kuriny',
    name: 'Рулет куриный',
    text: 'Светлое мясо под золотистой корочкой.',
    price: null
  },
  {
    id: 'kurica',
    name: 'Курица копчёная',
    text: 'Половинками, с румяной золотистой кожей.',
    price: null,
    photo: 'kurica'
  },
  {
    id: 'file-na-shpazhkah',
    name: 'Утиное филе на шпажках',
    text: 'Кусочки утки с кожей, нанизаны на деревянные шпажки.',
    price: null,
    photo: 'file-na-shpazhkah'
  },
  {
    id: 'kolbasa',
    name: 'Колбасы',
    text: 'Несколько видов. Какие есть на этой неделе, подскажем при заказе.',
    price: null,
    photo: 'kolbasa'
  },
  {
    id: 'korejka',
    name: 'Корейка свиная',
    text: 'Мясо на косточке с полоской сала.',
    price: null
  },
  {
    id: 'karbonat',
    name: 'Карбонат свиной',
    text: 'Цельный кусок без кости, ровно режется на бутерброды.',
    price: null,
    photo: 'karbonat'
  },
  {
    id: 'grudinka',
    name: 'Грудинка свиная',
    text: 'Цельный кусок, на срезе чередуются слои мяса и сала.',
    price: null,
    photo: 'grudinka-shpagat'
  },
  {
    id: 'svinina',
    name: 'Свинина горячего копчения',
    text: 'Готова к столу: можно есть сразу или подать к гарниру.',
    price: null,
    photo: 'grudinka'
  },
  {
    id: 'govyadina',
    name: 'Говядина горячего копчения',
    text: 'Тёмная корочка снаружи, плотное мясо внутри.',
    price: null
  },
  {
    id: 'forel',
    name: 'Форель холодного копчения',
    text: 'Рыба из Кыргызстана. Нарежьте тонко и подавайте.',
    price: null
  }
]

export const productOf = (id: string) => products.find((p) => p.id === id)
export const pictureOf = (id: string) => `${import.meta.env.BASE_URL}products/${id}.webp`
