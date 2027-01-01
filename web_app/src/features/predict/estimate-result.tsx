import {
  IconAlertTriangle,
  IconArrowDown,
  IconArrowUp,
  IconChevronDown,
  IconClock,
  IconMap,
  IconReceipt,
} from '@tabler/icons-react';
import { useState } from 'react';
import type { ReactNode } from 'react';

import type { AccuracySummary, EstimateResponse } from '@/api/generated/zod';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { formatBlockAddress, formatDate, formatMonth, formatPrice } from '@/lib/format';
import { toTitleCase } from '@/lib/utils';

const describeAccuracy = ({ test_year, flats_in_10 }: AccuracySummary) =>
  `Tested on ${test_year} sales: within 10% of the actual price for ${flats_in_10} in 10 flats.`;

export function EmptyResults({ accuracy }: { accuracy?: AccuracySummary }) {
  return (
    <div className='flex min-h-64 flex-col items-center justify-center gap-3 rounded-xl border border-dashed border-primary/30 bg-primary/5 p-8 text-center'>
      <span className='flex size-12 items-center justify-center rounded-full bg-primary/10 text-primary'>
        <IconReceipt className='size-6' />
      </span>
      <p className='font-heading text-lg font-medium'>Your estimate will appear here</p>
      <p className='max-w-sm text-sm text-muted-foreground'>
        Fill in the flat details and select Predict price to see the estimated resale price.
      </p>
      {accuracy && <p className='max-w-sm text-sm text-muted-foreground'>{describeAccuracy(accuracy)}</p>}
    </div>
  );
}

export function PredictionError() {
  return (
    <div
      role='alert'
      className='flex min-h-64 flex-col items-center justify-center gap-2 rounded-xl border border-destructive/40 bg-destructive/5 p-8 text-center'
    >
      <IconAlertTriangle className='size-6 text-destructive' />
      <p className='font-heading text-lg font-medium'>The price prediction is unavailable right now</p>
      <p className='max-w-sm text-sm text-muted-foreground'>
        Something went wrong while generating the estimate. Please try again later.
      </p>
    </div>
  );
}

export type EstimateResultsProps = {
  result: EstimateResponse;
  previous: EstimateResponse | null;
  recentSales: ReactNode;
  nearbyAmenities: ReactNode;
};

export function EstimateResults({ result, previous, recentSales, nearbyAmenities }: EstimateResultsProps) {
  const [openPanel, setOpenPanel] = useState<'sales' | 'amenities' | null>(null);
  const togglePanel = (panel: 'sales' | 'amenities') => setOpenPanel(current => (current === panel ? null : panel));

  return (
    <div className='flex flex-col gap-6'>
      <Card className='bg-linear-to-br from-primary/10 via-card to-card shadow-md ring-primary/20'>
        <CardHeader>
          <CardDescription>Estimated resale price</CardDescription>
          <CardTitle className='font-heading text-5xl font-semibold tracking-tight text-primary'>
            {formatPrice(result.estimated_price)}
          </CardTitle>
          <p className='text-sm text-muted-foreground'>
            {toTitleCase(result.inputs.flat_type)} · {formatBlockAddress(result.block)} · {result.inputs.floor_area_sqm}{' '}
            sqm
          </p>
          {previous && (
            <PreviousEstimate
              price={previous.estimated_price}
              change={result.estimated_price - previous.estimated_price}
            />
          )}
        </CardHeader>
        <CardContent className='gap-4'>
          <dl className='grid grid-cols-2 gap-x-6 border-t pt-4'>
            <Figure label='Remaining lease' value={`About ${Math.floor(result.remaining_lease_years)} years`} />
            <Figure label='Price per sqm' value={formatPrice(result.price_per_sqm)} />
          </dl>
          <EstimateNotice result={result} />
          <div className='grid gap-3 sm:grid-cols-2'>
            <Button
              variant={openPanel === 'sales' ? 'secondary' : 'outline'}
              size='lg'
              aria-expanded={openPanel === 'sales'}
              onClick={() => togglePanel('sales')}
            >
              <IconReceipt data-icon='inline-start' />
              Recent sales
            </Button>
            <Button
              variant={openPanel === 'amenities' ? 'secondary' : 'outline'}
              size='lg'
              aria-expanded={openPanel === 'amenities'}
              onClick={() => togglePanel('amenities')}
            >
              <IconMap data-icon='inline-start' />
              Nearby amenities
            </Button>
          </div>
        </CardContent>
      </Card>

      {openPanel === 'sales' && recentSales}
      {openPanel === 'amenities' && nearbyAmenities}
    </div>
  );
}

function PreviousEstimate({ price, change }: { price: number; change: number }) {
  const ChangeIcon = change > 0 ? IconArrowUp : IconArrowDown;

  return (
    <p className='flex flex-wrap items-center gap-x-2 text-sm'>
      <span className='text-muted-foreground'>Previous estimate: {formatPrice(price)}</span>
      {change === 0 ? (
        <span className='font-medium'>No change</span>
      ) : (
        <span className='flex items-center gap-1 font-medium'>
          <ChangeIcon className='size-4' />
          {change > 0 ? 'Up' : 'Down'} {formatPrice(Math.abs(change))}
        </span>
      )}
    </p>
  );
}

function EstimateNotice({ result }: { result: EstimateResponse }) {
  const [showDetails, setShowDetails] = useState(false);

  return (
    <div className='flex flex-col gap-2 rounded-lg border border-amber-400/40 bg-amber-400/10 px-4 py-3 text-sm'>
      <p className='font-medium'>{describeAccuracy(result.model.accuracy)}</p>
      <p className='flex items-start gap-2'>
        <IconClock className='mt-0.5 size-4 shrink-0' />
        <span>
          {result.data_updated_at
            ? `Data last updated: ${formatDate(result.data_updated_at)}`
            : 'Data update date unavailable'}
          <br />
          Model trained on sales up to {formatMonth(result.model.trained_to_month)}
        </span>
      </p>
      <p>
        This estimate is indicative only. It is based on past HDB resale transactions and is not a formal valuation.
      </p>
      <button
        type='button'
        className='flex w-fit items-center gap-1 font-medium underline-offset-4 hover:underline'
        aria-expanded={showDetails}
        onClick={() => setShowDetails(open => !open)}
      >
        Learn more
        <IconChevronDown
          className={showDetails ? 'size-4 rotate-180 transition-transform' : 'size-4 transition-transform'}
        />
      </button>
      {showDetails && (
        <div className='flex flex-col gap-2 border-t border-amber-400/40 pt-2'>
          <p>
            <strong>What the estimate is based on:</strong> a model trained on past HDB resale transactions from
            data.gov.sg, using the block's location and the flat details you entered.
          </p>
          <p>
            <strong>Limitations:</strong> the estimate does not consider the flat's condition, renovation, view, facing
            or exact position within the town, and prices may have changed since the data was last updated. Actual
            selling prices can differ from the estimate.
          </p>
          <p>For a formal valuation, consult a licensed appraiser.</p>
        </div>
      )}
      {result.warnings.map(({ code, message }) => (
        <p key={code} className='flex items-start gap-2'>
          <IconAlertTriangle className='mt-0.5 size-4 shrink-0' />
          {message}
        </p>
      ))}
    </div>
  );
}

function Figure({ label, value }: { label: string; value: string }) {
  return (
    <div className='flex flex-col gap-0.5'>
      <dt className='text-sm text-muted-foreground'>{label}</dt>
      <dd className='font-heading text-xl font-semibold'>{value}</dd>
    </div>
  );
}
