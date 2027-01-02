import { faker } from '@faker-js/faker';
import { HttpResponse } from 'msw';
import { useState } from 'react';

import { getGetAuthApiAuthMeMockHandler as mockMe } from '@/api/generated/msw/auth/auth.msw';
import {
  getGetMarketApiMarketPlacesSearchMockHandler as mockSearch,
  getGetMarketApiMarketTransactionsMockHandler as mockTransactions,
} from '@/api/generated/msw/market/market.msw';
import type { ApiErrorResponse, CheckAuthResponse, PlaceSearchItem, Sale } from '@/api/generated/zod';
import { MockApi } from '@/api/mocks/mock-api';

import { MOCK_SALES } from './mocks';
import type { TransactionFilters } from './schmea';
import { TransactionHistory } from './transaction-history';

const STREET = 'ANG MO KIO AVE 6';
const PLACES: PlaceSearchItem[] = [
  { street_name: STREET, town: 'ANG MO KIO' },
  { street_name: STREET, town: 'ANG MO KIO', block: '121', postal_code: '560121' },
  { street_name: STREET, town: 'ANG MO KIO', block: '123A', postal_code: '561123' },
];
const MONTHS = Array.from({ length: 24 }, (_, index) => {
  const month = 2025 * 12 + 1 + index;
  return `${Math.floor(month / 12)}-${String((month % 12) + 1).padStart(2, '0')}`;
});
const PERIOD_MONTHS: Record<string, number> = { '6m': 6, '1y': 12, '2y': 24 };

const me = (plan: CheckAuthResponse['plan']) => mockMe({ is_authenticated: true, username: 'Ju Jien', plan });

const searchHandler = mockSearch({ items: PLACES, has_more: true });

const createTransactionsHandler = (plan: CheckAuthResponse['plan'], sales: Sale[]) =>
  mockTransactions(({ request }) => {
    const params = new URL(request.url).searchParams;
    const period = params.get('period') ?? '6m';
    if (plan === 'free' && period !== '6m') {
      const body: ApiErrorResponse = { detail: { code: 'premium_required', message: 'This is a Premium feature' } };
      throw HttpResponse.json(body, { status: 403 });
    }

    const months = MONTHS.slice(-PERIOD_MONTHS[period]);
    const block = params.get('block');

    return {
      street_name: params.get('street') ?? STREET,
      block,
      from_month: months[0],
      flat_types: ['4 ROOM'],
      summary: {
        sale_count: 48,
        median_price: 648_000,
        lowest_price: 560_000,
        highest_price: 736_000,
      },
      months: months.map((month, idx) => {
        faker.seed(idx);
        return {
          month,
          median_price: 648_000 + faker.number.int({ min: 0, max: 10 }) * 10_00,
          sale_count: 12,
        };
      }),
      sales,
    };
  });

const freeHandlers = [me('free'), searchHandler, createTransactionsHandler('free', MOCK_SALES)];
const premiumHandlers = [me('premium'), searchHandler, createTransactionsHandler('premium', MOCK_SALES)];
const noSalesHandlers = [me('free'), searchHandler, createTransactionsHandler('free', [])];

function History({ initialFilters = { street: STREET } }: { initialFilters?: TransactionFilters }) {
  const [filters, setFilters] = useState(initialFilters);
  return <TransactionHistory filters={filters} onFiltersChange={setFilters} />;
}

export const NothingSelected = () => <MockApi handlers={freeHandlers} children={<History initialFilters={{}} />} />;
export const Free = () => <MockApi handlers={freeHandlers} children={<History />} />;
export const Premium = () => (
  <MockApi handlers={premiumHandlers} children={<History initialFilters={{ street: STREET, period: '2y' }} />} />
);
export const NoSales = () => (
  <MockApi
    handlers={noSalesHandlers}
    children={<History initialFilters={{ street: STREET, block: '121', flat_type: '4 ROOM' }} />}
  />
);
