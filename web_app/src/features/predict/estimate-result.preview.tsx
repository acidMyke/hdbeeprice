import type { EstimateResponse } from '@/api/generated/zod';

import { EmptyResults, EstimateResults, PredictionError } from './estimate-result';

const RESULT: EstimateResponse = {
  estimated_price: 545_000,
  price_per_sqm: 5_924,
  remaining_lease_years: 53.5,
  valuation_month: '2027-01-01',
  estimated_at: '2027-01-01T04:00:00Z',
  inputs: {
    postal_code: '560123',
    flat_type: '4 ROOM',
    flat_model: 'Improved',
    flat_model_source: 'input',
    floor_area_sqm: 92,
    storey_range: '07 TO 09',
    lease_commence_year: 1981,
    lease_commence_year_source: 'block',
  },
  block: {
    id: 'sample',
    postal_code: '560123',
    block: '123A',
    street_name: 'ANG MO KIO AVE 6',
    town: 'ANG MO KIO',
    latitude: 1.37,
    longitude: 103.84,
    max_floor_lvl: 11,
  },
  model: {
    id: '5f0c4a52-7a53-4b0e-9a0e-0d6c1f1f3a10',
    trained_to_month: '2026-12-01',
    accuracy: { flats_in_10: 9, test_rows: 25_000, test_year: 2026, within_10pct: 0.92 },
  },
  data_updated_at: '2026-12-31T04:00:00Z',
  warnings: [],
};

const WARNINGS: EstimateResponse['warnings'] = [
  {
    code: 'flat_model_assumed',
    message: 'We assumed the flat model Improved, the most common one for 4 ROOM flats in this block',
  },
  { code: 'flat_type_not_sold_in_block', message: 'There are no past sales of 4 ROOM flats in this block' },
  { code: 'floor_area_unusual', message: 'Past sales of 4 ROOM flats are between 74 and 145 sqm' },
];

type ResultProps = {
  result?: EstimateResponse;
  previousPrice?: number;
};

function Result({ result = RESULT, previousPrice }: ResultProps) {
  return (
    <EstimateResults
      result={result}
      previous={previousPrice === undefined ? null : { ...RESULT, estimated_price: previousPrice }}
      recentSales={<p className='rounded-lg border border-dashed p-6 text-center'>Recent sales panel</p>}
      nearbyAmenities={<p className='rounded-lg border border-dashed p-6 text-center'>Nearby amenities panel</p>}
    />
  );
}

export const Empty = () => <EmptyResults accuracy={RESULT.model.accuracy} />;
export const FirstEstimate = () => <Result />;
export const PriceUp = () => <Result previousPrice={520_000} />;
export const PriceDown = () => <Result previousPrice={560_000} />;
export const PriceUnchanged = () => <Result previousPrice={RESULT.estimated_price} />;
export const WarningsAndNoDataDate = () => <Result result={{ ...RESULT, data_updated_at: null, warnings: WARNINGS }} />;
export const Failed = () => <PredictionError />;
