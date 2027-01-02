import { getGetMarketApiMarketRecentSalesMockHandler as mockRecentSales } from '@/api/generated/msw/market/market.msw';
import { MockApi } from '@/api/mocks/mock-api';

import { MOCK_SALES_MEDIAN, MOCK_SALES } from './mocks';
import { RecentSalesSection } from './recent-sales-section';

const salesHandlers = [
  mockRecentSales(({ request }) => {
    const estimate = Number(new URL(request.url).searchParams.get('estimated_price'));
    const difference = estimate - MOCK_SALES_MEDIAN;
    return {
      from_month: '2026-08',
      median_price: MOCK_SALES_MEDIAN,
      difference,
      difference_percent: Math.round((difference / MOCK_SALES_MEDIAN) * 1000) / 10,
      sales: MOCK_SALES,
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

const Section = ({ estimatedPrice = MOCK_SALES_MEDIAN }: { estimatedPrice?: number }) => (
  <RecentSalesSection town='ANG MO KIO' flatType='4 ROOM' estimatedPrice={estimatedPrice} />
);

export const AboveMedian = () => (
  <MockApi handlers={salesHandlers} children={<Section estimatedPrice={MOCK_SALES_MEDIAN + 48_000} />} />
);
export const BelowMedian = () => (
  <MockApi handlers={salesHandlers} children={<Section estimatedPrice={MOCK_SALES_MEDIAN - 62_000} />} />
);
export const SameAsMedian = () => <MockApi handlers={salesHandlers} children={<Section />} />;
export const NoSales = () => <MockApi handlers={noSalesHandlers} children={<Section />} />;
