import { faker } from '@faker-js/faker';

import { median } from '@/lib/format';

const STREET = 'ANG MO KIO AVE 6';
const BLOCKS = ['121', '122', '123A', '124'];

/** Made-up sales, the same on every load: `perMonth` for each month, latest first */
export const MOCK_SALES = ['2026-11', '2026-10', '2026-09', '2026-08'].flatMap((month, monthIndex) =>
  Array.from({ length: 12 }, (_, index) => {
    const lowestStorey = ((index * 3 + monthIndex) % 4) * 3 + 1;
    const storeys = [lowestStorey, lowestStorey + 2].map(storey => String(storey).padStart(2, '0'));

    faker.seed(index * 1000 + monthIndex);
    return {
      id: `${month}-${index}`,
      month,
      block: faker.helpers.arrayElement(BLOCKS),
      street_name: STREET,
      flat_type: '4 ROOM',
      storey_range: storeys.join(' TO '),
      floor_area_sqm: 92,
      resale_price: 560_000 + faker.number.int({ min: 0, max: 22 }) * 8_000,
    };
  }),
);
export const MOCK_SALES_MEDIAN = median(MOCK_SALES.map(sale => sale.resale_price));
