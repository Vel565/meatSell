import type { PhotoName } from '@/data/photos'

export type ProductId =
  | 'rulet-svinoy'
  | 'rulet-kuriny'
  | 'kurica'
  | 'file-na-shpazhkah'
  | 'kurinaya-grudka'
  | 'vetchina'
  | 'busido'
  | 'servelat'
  | 'yazyk'
  | 'kazy'
  | 'semga'
  | 'holodec'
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
  /** Цена за кг (или за штуку, если unit: 'шт') в currency. null — на карточке «Цену подскажем» */
  price: number | null
  /** Продаётся поштучно. Не указано — на вес */
  unit?: 'шт'
  /** Фото из public/photos. Без него на карточке рисунок из public/products */
  photo?: PhotoName
  /** Нет ни фото, ни рисунка: вместо снимка плашка со значком */
  icon?: 'poultry' | 'ham' | 'sausage' | 'beef' | 'fish' | 'soup'
  /** Наличие на этой неделе: 'in' — есть, 'few' — осталось мало, 'out' — закончилось, заказать нельзя. Не указано — метки нет */
  stock?: 'in' | 'few' | 'out'
  /** Метка «Хит» */
  hit?: boolean
}

/** Знак валюты после цены */
export const currency = '₸'
/** Шаг заказа: полкило или одна штука */
export const stepOf = (p: Product) => (p.unit ? 1 : 0.5)

export const products: Product[] = [
  {
    id: 'rulet-svinoy',
    name: 'Рулет свиной',
    text: 'Скручен и перевязан шпагатом, на срезе видна спираль мяса и сала.',
    price: 6500,
    photo: 'rulet-svinoy'
  },
  {
    id: 'rulet-kuriny',
    name: 'Рулет куриный с сухофруктами',
    text: 'Светлое мясо с сухофруктами под золотистой корочкой.',
    price: 6500
  },
  {
    id: 'kurica',
    name: 'Курица копчёная',
    text: 'Половинками, с румяной золотистой кожей.',
    price: 4500,
    photo: 'kurica'
  },
  {
    id: 'file-na-shpazhkah',
    name: 'Утиное филе на шпажках',
    text: 'Кусочки утки с кожей, нанизаны на деревянные шпажки.',
    price: 5300,
    photo: 'file-na-shpazhkah'
  },
  {
    id: 'karbonat',
    name: 'Карбонат свиной',
    text: 'Цельный кусок без кости, ровно режется на бутерброды.',
    price: 7000,
    photo: 'karbonat'
  },
  {
    id: 'korejka',
    name: 'Корейка свиная',
    text: 'Мясо на косточке с полоской сала.',
    price: 5800
  },
  {
    id: 'govyadina',
    name: 'Говядина деликатесная',
    text: 'Кусковая, горячего копчения. Тёмная корочка снаружи, плотное мясо внутри.',
    price: 13000
  },
  {
    id: 'kurinaya-grudka',
    name: 'Куриная грудка',
    text: 'Копчёное белое мясо курицы.',
    price: 6000,
    icon: 'poultry'
  },
  {
    id: 'vetchina',
    name: 'Ветчина куриная',
    text: 'Из куриного мяса, для бутербродов и нарезки.',
    price: 6500,
    icon: 'ham'
  },
  {
    id: 'busido',
    name: 'Колбаса «Бусидо»',
    text: 'Копчёная колбаса, вес выберете сами.',
    price: 8000,
    icon: 'sausage'
  },
  {
    id: 'servelat',
    name: 'Сервелат',
    text: 'Колбаса для нарезки и бутербродов.',
    price: 7500,
    icon: 'sausage'
  },
  {
    id: 'kazy',
    name: 'Казы варёно-копчёные',
    text: 'Традиционная колбаса из конины.',
    price: 13500,
    icon: 'sausage'
  },
  {
    id: 'yazyk',
    name: 'Язык говяжий копчёный',
    text: 'Уже нарезан порциями.',
    price: 6000,
    unit: 'шт',
    icon: 'beef'
  },
  {
    id: 'semga',
    name: 'Сёмга холодного копчения',
    text: 'Красная рыба. Нарежьте тонко и подавайте.',
    price: 13000,
    icon: 'fish'
  },
  {
    id: 'holodec',
    name: 'Холодец',
    text: 'Готов к столу.',
    price: 3000,
    unit: 'шт',
    icon: 'soup'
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
    id: 'forel',
    name: 'Форель холодного копчения',
    text: 'Рыба из Кыргызстана. Нарежьте тонко и подавайте.',
    price: null
  },
  {
    id: 'kolbasa',
    name: 'Другие колбасы',
    text: 'Какие есть на этой неделе, подскажем при заказе.',
    price: null,
    photo: 'kolbasa'
  }
]

export const productOf = (id: string) => products.find((p) => p.id === id)
export const pictureOf = (id: string) => `${import.meta.env.BASE_URL}products/${id}.webp`
