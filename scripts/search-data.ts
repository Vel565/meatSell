import { contacts } from '../src/data/contacts'
import { products, type Product } from '../src/data/products'

/** Дни продажи для поисковиков. Те же, что SALE_DAYS в src/utils/schedule.ts */
const DAYS = ['Friday', 'Saturday', 'Sunday']

const imageOf = (p: Product) => (p.photo ? `photos/${p.photo}.webp` : p.icon ? null : `products/${p.id}.webp`)

/**
 * Описание магазина и товаров с ценами для Google и Яндекса (schema.org, JSON-LD).
 * Собирается из src/data, отдельно заполнять не нужно. site — полный адрес сайта без / в конце.
 */
export function searchData(site: string): string {
  const [opens, closes] = contacts.hours.match(/\d{1,2}:\d{2}/g) ?? []
  const offers = products
    .filter((p) => p.price !== null)
    .map((p) => {
      const image = imageOf(p)
      return {
        '@type': 'Offer',
        priceSpecification: {
          '@type': 'UnitPriceSpecification',
          price: p.price,
          priceCurrency: 'KZT',
          // Коды единиц UN/CEFACT: килограмм и штука
          unitCode: p.unit ? 'H87' : 'KGM'
        },
        ...(p.stock && { availability: `https://schema.org/${{ in: 'InStock', few: 'LimitedAvailability', out: 'OutOfStock' }[p.stock]}` }),
        itemOffered: { '@type': 'Product', name: p.name, description: p.text, ...(image && { image: `${site}/${image}` }) }
      }
    })
  const data = {
    '@context': 'https://schema.org',
    '@type': 'Store',
    name: 'Дымок',
    description: 'Копчёное мясо и рыба на ольховой щепе',
    url: `${site}/`,
    image: `${site}/og.jpg`,
    ...(contacts.phone && { telephone: contacts.phone }),
    address: {
      '@type': 'PostalAddress',
      addressCountry: 'KZ',
      addressLocality: contacts.city,
      ...(contacts.address && { streetAddress: contacts.address })
    },
    ...(opens && closes && { openingHoursSpecification: { '@type': 'OpeningHoursSpecification', dayOfWeek: DAYS, opens, closes } }),
    currenciesAccepted: 'KZT',
    hasOfferCatalog: { '@type': 'OfferCatalog', name: 'Ассортимент', itemListElement: offers }
  }
  // «<» внутри script могла бы закрыть тег раньше времени
  return JSON.stringify(data).replace(/</g, '\\u003c')
}
