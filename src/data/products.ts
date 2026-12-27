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
  | 'krakovskaya'
  | 'yazyk'
  | 'kazy'
  | 'semga'
  | 'holodec'
  | 'korejka'
  | 'karbonat'
  | 'govyadina'
  | 'forel'

/** Разделы каталога в том порядке, в каком идут кнопки. Пустой раздел сайт не показывает */
export const categories = {
  poultry: 'Птица',
  pork: 'Свинина',
  beef: 'Говядина и казы',
  sausage: 'Колбасы',
  fish: 'Рыба',
  aspic: 'Холодец'
}
export type Category = keyof typeof categories

export interface Product {
  id: ProductId
  category: Category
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
    category: 'pork',
    name: 'Рулет свиной',
    text: 'Скручен и перевязан шпагатом, на срезе видна спираль мяса и сала.',
    price: 6500,
    photo: 'rulet-svinoy'
  },
  {
    id: 'rulet-kuriny',
    category: 'poultry',
    name: 'Рулет куриный с сухофруктами',
    text: 'Светлое мясо с сухофруктами под золотистой корочкой.',
    price: 6500
  },
  {
    id: 'kurica',
    category: 'poultry',
    name: 'Курица копчёная',
    text: 'Половинками, с румяной золотистой кожей.',
    price: 4500,
    photo: 'kurica'
  },
  {
    id: 'file-na-shpazhkah',
    category: 'poultry',
    name: 'Утиное филе на шпажках',
    text: 'Кусочки утки с кожей, нанизаны на деревянные шпажки.',
    price: 5300,
    photo: 'file-na-shpazhkah'
  },
  {
    id: 'karbonat',
    category: 'pork',
    name: 'Карбонат свиной',
    text: 'Свинина горячего копчения. Цельный кусок без кости, ровно режется на бутерброды.',
    price: 7000,
    photo: 'karbonat'
  },
  {
    id: 'korejka',
    category: 'pork',
    name: 'Корейка (грудинка)',
    text: 'Свинина горячего копчения. На срезе чередуются слои мяса и сала.',
    price: 5800,
    photo: 'grudinka-shpagat'
  },
  {
    id: 'govyadina',
    category: 'beef',
    name: 'Говядина деликатесная',
    text: 'Кусковая, горячего копчения. Тёмная корочка снаружи, плотное мясо внутри.',
    price: 13000
  },
  {
    id: 'kurinaya-grudka',
    category: 'poultry',
    name: 'Куриная грудка',
    text: 'Копчёное белое мясо курицы.',
    price: 6000
  },
  {
    id: 'busido',
    category: 'sausage',
    name: 'Колбаса «Бусидо»',
    text: 'В тёмной оболочке, на срезе крупные кусочки мяса.',
    price: 8000,
    photo: 'kolbasa-chernaya'
  },
  {
    id: 'krakovskaya',
    category: 'sausage',
    name: 'Колбаса «Краковская»',
    text: 'Копчёная колбаса кольцами.',
    price: 8500,
    photo: 'kolbaski'
  },
  {
    id: 'servelat',
    category: 'sausage',
    name: 'Сервелат',
    text: 'Колбаса для нарезки и бутербродов.',
    price: 7500,
    photo: 'kolbasa'
  },
  {
    id: 'vetchina',
    category: 'sausage',
    name: 'Ветчина куриная',
    text: 'Из куриного мяса, для бутербродов и нарезки.',
    price: 6500,
    photo: 'kolbasa-svetlaya'
  },
  {
    id: 'kazy',
    category: 'beef',
    name: 'Казы варёно-копчёные',
    text: 'Традиционная колбаса из конины.',
    price: 13500
  },
  {
    id: 'yazyk',
    category: 'beef',
    name: 'Язык говяжий копчёный',
    text: 'Уже нарезан порциями.',
    price: 6000,
    unit: 'шт'
  },
  {
    id: 'semga',
    category: 'fish',
    name: 'Сёмга холодного копчения',
    text: 'Красная рыба. Нарежьте тонко и подавайте.',
    price: 13000
  },
  {
    id: 'holodec',
    category: 'aspic',
    name: 'Холодец',
    text: 'Готов к столу.',
    price: 3000,
    unit: 'шт'
  },
  {
    id: 'forel',
    category: 'fish',
    name: 'Форель холодного копчения',
    text: 'Рыба из Кыргызстана. Нарежьте тонко и подавайте.',
    price: 9500
  }
]

export const productOf = (id: string) => products.find((p) => p.id === id)
export const pictureOf = (id: string) => `${import.meta.env.BASE_URL}products/${id}.webp`
