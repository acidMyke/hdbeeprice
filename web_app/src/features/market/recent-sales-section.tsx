import { IconArrowDown, IconArrowUp, IconReceipt, IconSelector } from '@tabler/icons-react';
import { useMemo, useState } from 'react';

import { Badge } from '@/components/ui/badge';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { formatPrice, median } from '@/lib/format';
import type { FlatType } from '@/lib/hdb';
import type { Town } from '@/lib/towns';
import { toTitleCase } from '@/lib/utils';

export type RecentSale = {
  month: string;
  block: string;
  street: string;
  storeyRange: string;
  floorAreaSqm: number;
  price: number;
};

export type RecentSalesSectionProps = {
  sales: RecentSale[];
  town: Town;
  flatType: FlatType;
  /** Compared with the prices of the sales */
  estimatedPrice: number;
};

type SortKey = 'month' | 'floorAreaSqm' | 'price';
type Sort = { key: SortKey; direction: 'asc' | 'desc' };

export function RecentSalesSection({ sales, town, flatType, estimatedPrice }: RecentSalesSectionProps) {
  const [sort, setSort] = useState<Sort>({ key: 'month', direction: 'desc' });

  const sortedSales = useMemo(() => {
    const factor = sort.direction === 'asc' ? 1 : -1;
    return [...sales].sort((a, b) => {
      const left = a[sort.key];
      const right = b[sort.key];
      if (typeof left === 'string' && typeof right === 'string') return left.localeCompare(right) * factor;
      return ((left as number) - (right as number)) * factor;
    });
  }, [sales, sort]);

  const toggleSort = (key: SortKey) =>
    setSort(current =>
      current.key === key
        ? { key, direction: current.direction === 'asc' ? 'desc' : 'asc' }
        : { key, direction: key === 'month' ? 'desc' : 'asc' },
    );

  return (
    <Card>
      <CardHeader>
        <CardTitle className='flex items-center gap-2'>
          <IconReceipt className='size-4' />
          Recent sales
          <Badge variant='outline'>Sample</Badge>
        </CardTitle>
        <CardDescription>
          {toTitleCase(flatType)} flats sold in {toTitleCase(town)} in the past 12 months.
        </CardDescription>
      </CardHeader>
      <CardContent>
        {sales.length === 0 ? (
          <p className='rounded-lg border border-dashed px-4 py-6 text-center text-sm text-muted-foreground'>
            No recent sales found for this town and flat type.
          </p>
        ) : (
          <>
            <PriceComparisonBar
              estimate={estimatedPrice}
              median={median(sales.map(sale => sale.price))}
              prices={sales.map(sale => sale.price)}
            />
            <Table>
              <TableHeader>
                <TableRow>
                  <SortableHead label='Month' sortKey='month' sort={sort} onSort={toggleSort} />
                  <TableHead>Block</TableHead>
                  <TableHead>Street</TableHead>
                  <TableHead>Storey</TableHead>
                  <SortableHead
                    label='Floor area'
                    sortKey='floorAreaSqm'
                    sort={sort}
                    onSort={toggleSort}
                    align='right'
                  />
                  <SortableHead label='Resale price' sortKey='price' sort={sort} onSort={toggleSort} align='right' />
                </TableRow>
              </TableHeader>
              <TableBody>
                {sortedSales.map((sale, index) => (
                  <TableRow key={`${sale.month}-${sale.block}-${index}`}>
                    <TableCell>{sale.month}</TableCell>
                    <TableCell>{sale.block}</TableCell>
                    <TableCell>{sale.street}</TableCell>
                    <TableCell>{sale.storeyRange.toLowerCase()}</TableCell>
                    <TableCell className='text-right'>{sale.floorAreaSqm} sqm</TableCell>
                    <TableCell className='text-right'>{formatPrice(sale.price)}</TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </>
        )}
      </CardContent>
    </Card>
  );
}

function SortableHead({
  label,
  sortKey,
  sort,
  onSort,
  align = 'left',
}: {
  label: string;
  sortKey: SortKey;
  sort: Sort;
  onSort: (key: SortKey) => void;
  align?: 'left' | 'right';
}) {
  const isActive = sort.key === sortKey;
  const SortIcon = !isActive ? IconSelector : sort.direction === 'asc' ? IconArrowUp : IconArrowDown;

  return (
    <TableHead
      className={align === 'right' ? 'text-right' : undefined}
      aria-sort={isActive ? (sort.direction === 'asc' ? 'ascending' : 'descending') : 'none'}
    >
      <button
        type='button'
        className='inline-flex items-center gap-1 hover:text-foreground'
        onClick={() => onSort(sortKey)}
      >
        {label}
        <SortIcon className='size-3.5' />
      </button>
    </TableHead>
  );
}

/** US06: shows where the estimate and the median sit within the range of recent sale prices. */
function PriceComparisonBar({ estimate, median, prices }: { estimate: number; median: number; prices: number[] }) {
  const low = Math.min(...prices, estimate);
  const high = Math.max(...prices, estimate);
  const position = (value: number) => (high === low ? 50 : ((value - low) / (high - low)) * 100);

  return (
    <div className='flex flex-col gap-3 rounded-lg bg-muted/50 px-4 py-4 text-sm'>
      <div className='flex flex-wrap items-center gap-x-6 gap-y-2'>
        <span className='flex items-center gap-2'>
          <span className='size-3 rounded-full bg-primary' />
          Your estimate <strong className='text-foreground'>{formatPrice(estimate)}</strong>
        </span>
        <span className='flex items-center gap-2'>
          <span className='h-3 w-0.5 bg-foreground' />
          Median of {prices.length} recent sales <strong className='text-foreground'>{formatPrice(median)}</strong>
        </span>
      </div>
      <div className='relative mx-2 my-2 h-2 rounded-full bg-linear-to-r from-primary/15 to-primary/50'>
        {prices.map((price, index) => (
          <span
            key={`${price}-${index}`}
            className='absolute top-1/2 size-1.5 -translate-x-1/2 -translate-y-1/2 rounded-full bg-primary/60'
            style={{ left: `${position(price)}%` }}
          />
        ))}
        <span
          className='absolute top-1/2 h-5 w-0.5 -translate-x-1/2 -translate-y-1/2 bg-foreground'
          style={{ left: `${position(median)}%` }}
          title={`Median ${formatPrice(median)}`}
        />
        <span
          className='absolute top-1/2 size-4 -translate-x-1/2 -translate-y-1/2 rounded-full border-2 border-background bg-primary shadow'
          style={{ left: `${position(estimate)}%` }}
          title={`Your estimate ${formatPrice(estimate)}`}
        />
      </div>
      <div className='flex justify-between text-xs text-muted-foreground'>
        <span>Lowest {formatPrice(low)}</span>
        <span>Highest {formatPrice(high)}</span>
      </div>
    </div>
  );
}
