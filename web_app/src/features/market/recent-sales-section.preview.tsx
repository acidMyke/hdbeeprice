import { faker } from '@faker-js/faker';

import { getGetMarketApiMarketRecentSalesMockHandler as mockRecentSales } from '@/api/generated/msw/market/market.msw';
import { MockApi } from '@/api/mocks/mock-api';
import { median } from '@/lib/format';

import { RecentSalesSection } from './recent-sales-section';

const STREET = 'ANG MO KIO AVE 6';
const BLOCKS = ['121', '122', '123A', '124'];

/** Made-up sales, the same on every load: `perMonth` for each month, latest first */

// const SALES = createSales(['2026-08', '2026-09', '2026-10', '2026-11', '2026-12'], 12, '4 ROOM');
const SALES = ['2026-11', '2026-10', '2026-09', '2026-08'].flatMap((month, monthIndex) =>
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
const MEDIAN = median(SALES.map(sale => sale.resale_price));

const salesHandlers = [
  mockRecentSales(({ request }) => {
    const estimate = Number(new URL(request.url).searchParams.get('estimated_price'));
    const difference = estimate - MEDIAN;
    return {
      from_month: '2026-08',
      median_price: MEDIAN,
      difference,
      difference_percent: Math.round((difference / MEDIAN) * 1000) / 10,
      sales: SALES,
    };
  }),
];

const noSalesHandlers = [
  mockRecentSales({
    from_month: '2026-08',
    median_price: null,
    difference: null,
    difference_percent: null,
    sales: [],
  }),
];

const Section = ({ estimatedPrice = MEDIAN }: { estimatedPrice?: number }) => (
  <RecentSalesSection town='ANG MO KIO' flatType='4 ROOM' estimatedPrice={estimatedPrice} />
);

export const AboveMedian = () => (
  <MockApi handlers={salesHandlers} children={<Section estimatedPrice={MEDIAN + 48_000} />} />
);
export const BelowMedian = () => (
  <MockApi handlers={salesHandlers} children={<Section estimatedPrice={MEDIAN - 62_000} />} />
);
export const SameAsMedian = () => <MockApi handlers={salesHandlers} children={<Section />} />;
export const NoSales = () => <MockApi handlers={noSalesHandlers} children={<Section />} />;
