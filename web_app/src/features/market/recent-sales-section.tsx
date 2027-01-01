import { IconReceipt } from '@tabler/icons-react';
import type { ReactNode } from 'react';

import { useGetMarketApiMarketRecentSales } from '@/api/generated/client';
import type { RecentSalesResponse } from '@/api/generated/zod';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { FieldError } from '@/components/ui/field';
import { Skeleton } from '@/components/ui/skeleton';
import { formatMonth, formatPrice } from '@/lib/format';
import { toTitleCase } from '@/lib/utils';

import { PriceSpread } from './price-spread';
import { SalesTable } from './sales-table';

export type RecentSalesSectionProps = {
  town: string;
  flatType: string;
  estimatedPrice: number;
};

export function RecentSalesSection({ town, flatType, estimatedPrice }: RecentSalesSectionProps) {
  const { data, isFetching, refetch } = useGetMarketApiMarketRecentSales({
    town,
    flat_type: flatType,
    estimated_price: estimatedPrice,
  });

  let content: ReactNode;
  if (data) {
    content = <RecentSales data={data} estimatedPrice={estimatedPrice} />;
  } else if (isFetching) {
    content = (
      <>
        <div className='grid gap-4 sm:grid-cols-2'>
          <Skeleton className='h-44' />
          <Skeleton className='h-44' />
        </div>
        <Skeleton className='h-80' />
      </>
    );
  } else {
    content = (
      <div className='flex flex-wrap items-center gap-3'>
        <FieldError>Could not load the recent sales</FieldError>
        <Button type='button' size='sm' variant='outline' onClick={() => void refetch()}>
          Try again
        </Button>
      </div>
    );
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle className='flex items-center gap-2'>
          <IconReceipt className='size-4' />
          Recent sales
        </CardTitle>
        <CardDescription>
          {toTitleCase(flatType)} flats sold in {toTitleCase(town)} in the past 6 months
          {data && ` (since ${formatMonth(data.from_month)})`}.
        </CardDescription>
      </CardHeader>
      <CardContent className='gap-4'>{content}</CardContent>
    </Card>
  );
}

function RecentSales({ data, estimatedPrice }: { data: RecentSalesResponse; estimatedPrice: number }) {
  const { sales, median_price, difference, difference_percent } = data;

  if (median_price === null || difference === null || difference_percent === null) {
    return (
      <p className='rounded-lg border border-dashed px-4 py-6 text-center text-muted-foreground'>
        No recent sales found for this town and flat type in the past 6 months.
      </p>
    );
  }

  return (
    <>
      <div className='grid gap-4 sm:grid-cols-2'>
        <div className='flex flex-col justify-between gap-4 rounded-lg bg-muted/50 p-4'>
          <dl className='grid grid-cols-2 gap-4'>
            <Figure label='Your estimate' value={formatPrice(estimatedPrice)} />
            <Figure label='Median of recent sales' value={formatPrice(median_price)} />
          </dl>
          <p>
            {difference === 0 ? (
              'Your estimate is the same as the median.'
            ) : (
              <>
                Your estimate is{' '}
                <strong>
                  {formatPrice(Math.abs(difference))} ({Math.abs(difference_percent)}%)
                </strong>{' '}
                {difference > 0 ? 'above' : 'below'} the median.
              </>
            )}
          </p>
        </div>
        <div className='flex flex-col gap-3 rounded-lg border p-4'>
          <h3 className='font-medium'>Price spread</h3>
          <PriceSpread prices={sales.map(sale => sale.resale_price)} median={median_price} estimate={estimatedPrice} />
        </div>
      </div>
      <SalesTable sales={sales} />
    </>
  );
}

function Figure({ label, value }: { label: string; value: string }) {
  return (
    <div className='flex flex-col justify-between gap-0.5'>
      <dt className='text-muted-foreground'>{label}</dt>
      <dd className='font-heading text-xl font-semibold'>{value}</dd>
    </div>
  );
}
