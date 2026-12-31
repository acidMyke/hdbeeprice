import {
  IconAlertTriangle,
  IconChevronDown,
  IconClock,
  IconInfoCircle,
  IconMap,
  IconReceipt,
} from '@tabler/icons-react';
import { useState } from 'react';
import type { ReactNode } from 'react';

import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { formatPrice } from '@/lib/format';
import { CURRENT_YEAR, HDB_LEASE_YEARS } from '@/lib/hdb';
import { toTitleCase } from '@/lib/utils';

import type { EstimateResult } from './types';

export function EmptyResults() {
  return (
    <div className='flex min-h-64 flex-col items-center justify-center gap-3 rounded-xl border border-dashed border-primary/30 bg-primary/5 p-8 text-center'>
      <span className='flex size-12 items-center justify-center rounded-full bg-primary/10 text-primary'>
        <IconReceipt className='size-6' />
      </span>
      <p className='font-heading text-lg font-medium'>Your estimate will appear here</p>
      <p className='max-w-sm text-sm text-muted-foreground'>
        Fill in the flat details and select Predict Price to see the estimated resale price.
      </p>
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
  result: EstimateResult;
  /** Mounted while the user has "Compare with recent sales" open */
  recentSales: ReactNode;
  /** Mounted while the user has "Nearby amenities" open */
  nearbyAmenities: ReactNode;
};

export function EstimateResults({ result, recentSales, nearbyAmenities }: EstimateResultsProps) {
  const { input } = result;
  const remainingLease = HDB_LEASE_YEARS - (CURRENT_YEAR - input.leaseStartYear);
  const pricePerSqm = result.estimatedPrice / input.floorAreaSqm;
  const [showRecentSales, setShowRecentSales] = useState(false);
  const [showAmenities, setShowAmenities] = useState(false);

  return (
    <div className='flex flex-col gap-6'>
      <div
        role='note'
        className='flex items-start gap-2 rounded-lg border border-dashed bg-muted/50 px-4 py-3 text-sm text-muted-foreground'
      >
        <IconInfoCircle className='mt-0.5 size-4 shrink-0' />
        <span>
          <strong className='text-foreground'>Sample data.</strong> The prediction model and resale data are not
          connected yet, so the figures below are placeholders that show how the results will be laid out.
        </span>
      </div>

      {/* US01: estimated price */}
      <Card className='bg-linear-to-br from-primary/10 via-card to-card shadow-md ring-primary/20'>
        <CardHeader>
          <CardDescription>Estimated resale price</CardDescription>
          <CardTitle className='font-heading text-5xl font-semibold tracking-tight text-primary'>
            {formatPrice(result.estimatedPrice)}
          </CardTitle>
          <p className='text-sm text-muted-foreground'>
            {toTitleCase(input.flatType)} · {toTitleCase(input.town)} · {input.floorAreaSqm} sqm
          </p>
        </CardHeader>
        <CardContent className='gap-4'>
          <dl className='grid grid-cols-2 gap-x-6 gap-y-3 border-t pt-4 text-sm sm:grid-cols-3'>
            <Detail label='Town' value={toTitleCase(input.town)} />
            <Detail label='Flat type' value={toTitleCase(input.flatType)} />
            <Detail label='Floor area' value={`${input.floorAreaSqm} sqm`} />
            <Detail label='Storey range' value={input.storeyRange.toLowerCase()} />
            <Detail label='Lease start year' value={String(input.leaseStartYear)} />
            <Detail label='Remaining lease' value={`About ${Math.max(remainingLease, 0)} years`} />
            <Detail label='Price per sqm' value={formatPrice(pricePerSqm)} />
          </dl>
          {/* US12: data freshness and disclaimer, directly below the estimate */}
          <EstimateNotice dataLastUpdated={result.dataLastUpdated} />
        </CardContent>
      </Card>

      <div className='flex flex-wrap gap-3'>
        <Button
          variant={showRecentSales ? 'secondary' : 'outline'}
          aria-expanded={showRecentSales}
          onClick={() => setShowRecentSales(open => !open)}
        >
          <IconReceipt data-icon='inline-start' />
          Compare with recent sales
        </Button>
        <Button
          variant={showAmenities ? 'secondary' : 'outline'}
          aria-expanded={showAmenities}
          onClick={() => setShowAmenities(open => !open)}
        >
          <IconMap data-icon='inline-start' />
          Nearby amenities
        </Button>
      </div>

      {showRecentSales && recentSales}
      {showAmenities && nearbyAmenities}
    </div>
  );
}

function EstimateNotice({ dataLastUpdated }: { dataLastUpdated: string | null }) {
  const [showDetails, setShowDetails] = useState(false);

  return (
    <div className='flex flex-col gap-2 rounded-lg bg-muted/50 px-4 py-3 text-sm text-muted-foreground'>
      <p className='flex items-center gap-2'>
        <IconClock className='size-4 shrink-0' />
        {dataLastUpdated ? `Data last updated: ${dataLastUpdated}` : 'Data update date unavailable'}
      </p>
      <p>
        This estimate is indicative only. It is based on past HDB resale transactions and is not a formal valuation.
      </p>
      <button
        type='button'
        className='flex w-fit items-center gap-1 font-medium text-foreground underline-offset-4 hover:underline'
        aria-expanded={showDetails}
        onClick={() => setShowDetails(open => !open)}
      >
        Learn more
        <IconChevronDown
          className={showDetails ? 'size-4 rotate-180 transition-transform' : 'size-4 transition-transform'}
        />
      </button>
      {showDetails && (
        <div className='flex flex-col gap-2 border-t pt-2'>
          <p>
            <strong className='text-foreground'>What the estimate is based on:</strong> a model trained on past HDB
            resale transactions from data.gov.sg, using the town, flat type, floor area, storey range and lease start
            year you entered.
          </p>
          <p>
            <strong className='text-foreground'>Limitations:</strong> the estimate does not consider the flat’s
            condition, renovation, view, facing or exact position within the town, and prices may have changed since the
            data was last updated. Actual selling prices can differ from the estimate.
          </p>
          <p>For a formal valuation, consult a licensed appraiser.</p>
        </div>
      )}
    </div>
  );
}

function Detail({ label, value }: { label: string; value: string }) {
  return (
    <div className='flex flex-col gap-0.5'>
      <dt className='text-muted-foreground'>{label}</dt>
      <dd className='font-medium'>{value}</dd>
    </div>
  );
}
