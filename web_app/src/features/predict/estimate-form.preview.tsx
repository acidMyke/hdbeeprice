import { delay, HttpResponse } from 'msw';

import { usePostPredictApiPredict } from '@/api/generated/client';
import {
  getGetMarketApiMarketBlocksLookupMockHandler as mockLookup,
  getGetMarketApiMarketBlocksSearchMockHandler as mockSearch,
} from '@/api/generated/msw/market/market.msw';
import {
  getGetPredictApiPredictOptionsMockHandler as mockOptions,
  getPostPredictApiPredictMockHandler as mockEstimate,
  getPostPredictApiPredictResponseMock,
} from '@/api/generated/msw/predict/predict.msw';
import type { ApiErrorDetail, BlockLookup, EstimateOptions } from '@/api/generated/zod';
import { MockApi } from '@/api/mocks/mock-api';

import { EstimateForm } from './estimate-form';

const OPTIONS: EstimateOptions = {
  flat_types: ['3 ROOM', '4 ROOM', '5 ROOM', 'EXECUTIVE'],
  flat_models: ['DBSS', 'Improved', 'Model A', 'New Generation'],
  storey_ranges: ['01 TO 03', '04 TO 06', '07 TO 09', '10 TO 12', '13 TO 15', '16 TO 18'],
  floor_area_sqm: { min: 31, max: 280 },
  lease_commence_year: { min: 1966, max: 2022 },
  model: {
    id: '5f0c4a52-7a53-4b0e-9a0e-0d6c1f1f3a10',
    trained_to_month: '2026-11-01',
    accuracy: { flats_in_10: 9, test_rows: 25_000, test_year: 2026, within_10pct: 0.91 },
  },
};

const LOW_BLOCK: BlockLookup = {
  id: 'low',
  postal_code: '560123',
  block: '123A',
  street_name: 'ANG MO KIO AVE 6',
  town: 'ANG MO KIO',
  latitude: 1.37,
  longitude: 103.84,
  max_floor_lvl: 11,
  lease_commence_year: 1980,
  flat_types: ['3 ROOM', '4 ROOM'],
  common_flat_models: { '3 ROOM': 'New Generation', '4 ROOM': 'Improved' },
};

const TALL_BLOCK: BlockLookup = {
  ...LOW_BLOCK,
  id: 'tall',
  postal_code: '560456',
  block: '456',
  street_name: 'ANG MO KIO ST 44',
  max_floor_lvl: 40,
  lease_commence_year: 2012,
  flat_types: ['4 ROOM'],
  common_flat_models: { '4 ROOM': 'DBSS' },
};

const BLOCKS = [LOW_BLOCK, TALL_BLOCK];

const refuse = (status: number, detail: ApiErrorDetail): never => {
  throw HttpResponse.json({ detail }, { status });
};

const lookupHandler = mockLookup(({ request }) => {
  const postalCode = new URL(request.url).searchParams.get('postal_code');
  return (
    BLOCKS.find(block => block.postal_code === postalCode) ??
    refuse(404, {
      code: 'postal_code_not_found',
      message: 'There is no HDB block with this postal code',
      field: 'postal_code',
    })
  );
});

const searchHandler = mockSearch(({ request }) => {
  const digits = new URL(request.url).searchParams.get('q') ?? '';
  return { items: BLOCKS.filter(block => block.postal_code.startsWith(digits)), has_more: digits.length === 2 };
});

const baseHandlers = [mockOptions(OPTIONS), lookupHandler, searchHandler];
const acceptedHandlers = [
  ...baseHandlers,
  mockEstimate(() => delay(1000).then(() => getPostPredictApiPredictResponseMock())),
];
const fieldRefusalHandlers = [
  ...baseHandlers,
  mockEstimate(() =>
    refuse(422, {
      code: 'flat_model_required',
      message: 'There are no similar past sales, please pick the flat model',
      field: 'flat_model',
    }),
  ),
];
const formRefusalHandlers = [
  ...baseHandlers,
  mockEstimate(() => refuse(422, { code: 'block_not_supported', message: 'We cannot estimate this flat yet' })),
];
const noModelHandlers = [
  mockOptions(() => refuse(503, { code: 'no_published_model', message: 'Estimates are not available right now' })),
];

function Form() {
  return (
    <div className='flex max-w-sm flex-col gap-3'>
      <p className='text-sm text-muted-foreground'>
        Type 56 to list two blocks: {LOW_BLOCK.postal_code} has {LOW_BLOCK.max_floor_lvl} floors,{' '}
        {TALL_BLOCK.postal_code} has one flat type. Other postal codes are not found.
      </p>
      <EstimateForm estimate={usePostPredictApiPredict()} />
    </div>
  );
}

export const Default = () => <MockApi handlers={acceptedHandlers} children={<Form />} />;
export const FieldRefusal = () => <MockApi handlers={fieldRefusalHandlers} children={<Form />} />;
export const FormRefusal = () => <MockApi handlers={formRefusalHandlers} children={<Form />} />;
export const NoPublishedModel = () => <MockApi handlers={noModelHandlers} children={<Form />} />;
