import { IconLock, IconSearch } from '@tabler/icons-react';
import { keepPreviousData } from '@tanstack/react-query';
import { useId, useState } from 'react';
import type { ReactNode } from 'react';
import { CartesianGrid, Line, LineChart, XAxis, YAxis } from 'recharts';

import { useGetAuthApiAuthMe, useGetMarketApiMarketTransactions } from '@/api/generated/client';
import type { MonthlyMedian, SalesPeriod, SalesSummary, TransactionHistoryResponse } from '@/api/generated/zod';
import { UpgradeNotice } from '@/components/blocks/upgrade-notice';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { type ChartConfig, ChartContainer, ChartTooltip, ChartTooltipContent } from '@/components/ui/chart';
import { Field, FieldError, FieldLabel } from '@/components/ui/field';
import { Select, SelectContent, SelectGroup, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Skeleton } from '@/components/ui/skeleton';
import { formatCompactPrice, formatMonth, formatPlace, formatPrice, formatShortMonth } from '@/lib/format';
import { cn, toTitleCase } from '@/lib/utils';

import { PlaceSearch } from './place-search';
import { SalesTable } from './sales-table';
import type { TransactionFilters } from './schmea';

const FREE_PERIOD: SalesPeriod = '6m';
const PERIODS: { value: SalesPeriod; label: string }[] = [
  { value: '6m', label: '6 months' },
  { value: '1y', label: '1 year' },
  { value: '2y', label: '2 years' },
];
const ALL_FLAT_TYPES = 'all';

const getPeriodLabel = (period: SalesPeriod) => PERIODS.find(({ value }) => value === period)?.label;

export type TransactionHistoryProps = {
  filters: TransactionFilters;
  onFiltersChange: (filters: TransactionFilters) => void;
};

export function TransactionHistory({ filters, onFiltersChange }: TransactionHistoryProps) {
  const { street, block, flat_type: flatType, period = FREE_PERIOD } = filters;
  const isPremium = useGetAuthApiAuthMe().data?.plan === 'premium';
  const [lockedPeriod, setLockedPeriod] = useState<SalesPeriod | null>(null);
  const { data, error, isFetching, isPlaceholderData, refetch } = useGetMarketApiMarketTransactions(filters, {
    query: { enabled: Boolean(street), placeholderData: keepPreviousData },
  });

  const isRefused = error?.status === 403;
  const refusedPeriod = lockedPeriod ?? (isRefused ? period : null);

  const changeFilters = (changes: TransactionFilters) => {
    setLockedPeriod(null);
    onFiltersChange({ ...filters, ...changes });
  };
  const selectPeriod = (nextPeriod: SalesPeriod) => {
    if (isPremium || nextPeriod === FREE_PERIOD) changeFilters({ period: nextPeriod });
    else setLockedPeriod(nextPeriod);
  };

  let content: ReactNode;
  if (!street) {
    content = (
      <EmptyBox>
        <IconSearch className='size-6 text-primary' />
        <p>Search for a block or a street to see what its flats sold for.</p>
      </EmptyBox>
    );
  } else if (data) {
    const longerPeriod = PERIODS[PERIODS.findIndex(({ value }) => value === period) + 1];
    content = (
      <div className={cn('flex flex-col gap-6 transition-opacity', isPlaceholderData && 'opacity-50')}>
        <div className='flex flex-wrap items-end justify-between gap-3'>
          <div>
            <h2 className='font-heading text-xl font-semibold'>{formatPlace(data)}</h2>
            <p className='text-sm text-muted-foreground'>Sales since {formatMonth(data.from_month)}</p>
          </div>
          {data.block && (
            <Button variant='outline' size='sm' onClick={() => changeFilters({ block: undefined })}>
              See the whole street
            </Button>
          )}
        </div>
        {data.sales.length > 0 ? (
          <Results key={`${data.block} ${data.street_name}`} data={data} />
        ) : (
          <EmptyBox>
            <p className='font-medium text-foreground'>No transactions found</p>
            <p>Try a wider area or a longer period.</p>
            <div className='flex flex-wrap justify-center gap-2'>
              {flatType && (
                <Button variant='outline' size='sm' onClick={() => changeFilters({ flat_type: undefined })}>
                  Show all flat types
                </Button>
              )}
              {longerPeriod && (
                <Button variant='outline' size='sm' onClick={() => selectPeriod(longerPeriod.value)}>
                  {!isPremium && <IconLock data-icon='inline-start' />}
                  Show {longerPeriod.label}
                </Button>
              )}
            </div>
          </EmptyBox>
        )}
      </div>
    );
  } else if (isFetching) {
    content = (
      <div className='flex flex-col gap-6'>
        <Skeleton className='h-12 w-64' />
        <div className='grid gap-6 lg:grid-cols-[minmax(0,2fr)_minmax(0,1fr)]'>
          <Skeleton className='h-80' />
          <Skeleton className='h-80' />
        </div>
        <Skeleton className='h-96' />
      </div>
    );
  } else if (!isRefused) {
    content = (
      <div className='flex flex-wrap items-center gap-3'>
        <FieldError>Could not load the transactions.</FieldError>
        <Button type='button' size='sm' variant='outline' onClick={() => void refetch()}>
          Try again
        </Button>
      </div>
    );
  }

  return (
    <div className='flex flex-col gap-6'>
      <div className='grid items-end gap-4 md:grid-cols-[minmax(0,1fr)_12rem_auto]'>
        <PlaceSearch
          placeName={street ? formatPlace({ block, street_name: street }) : ''}
          onSelect={place =>
            changeFilters({ street: place.street_name, block: place.block ?? undefined, flat_type: undefined })
          }
        />
        <FlatTypeSelect
          value={flatType}
          flatTypes={data?.flat_types ?? []}
          disabled={!street}
          onChange={nextFlatType => changeFilters({ flat_type: nextFlatType })}
        />
        <PeriodButtons period={period} isPremium={isPremium} onSelect={selectPeriod} />
      </div>
      {refusedPeriod && (
        <UpgradeNotice title={`${getPeriodLabel(refusedPeriod)} of transactions is a Premium feature`}>
          Your Free plan shows the last {getPeriodLabel(FREE_PERIOD)}.
        </UpgradeNotice>
      )}
      {content}
    </div>
  );
}

function FlatTypeSelect({
  value,
  flatTypes,
  disabled,
  onChange,
}: {
  value: string | undefined;
  flatTypes: string[];
  disabled: boolean;
  onChange: (flatType: string | undefined) => void;
}) {
  const id = useId();
  const listedTypes = value && !flatTypes.includes(value) ? [...flatTypes, value] : flatTypes;
  const options = [
    { value: ALL_FLAT_TYPES, label: 'All flat types' },
    ...listedTypes.map(type => ({ value: type, label: toTitleCase(type) })),
  ];

  return (
    <Field>
      <FieldLabel htmlFor={id}>Flat type</FieldLabel>
      <Select
        items={options}
        disabled={disabled}
        value={value ?? ALL_FLAT_TYPES}
        onValueChange={next => onChange(next === ALL_FLAT_TYPES || next === null ? undefined : next)}
      >
        <SelectTrigger id={id} className='w-full'>
          <SelectValue />
        </SelectTrigger>
        <SelectContent>
          <SelectGroup>
            {options.map(option => (
              <SelectItem key={option.value} value={option.value}>
                {option.label}
              </SelectItem>
            ))}
          </SelectGroup>
        </SelectContent>
      </Select>
    </Field>
  );
}

function PeriodButtons({
  period,
  isPremium,
  onSelect,
}: {
  period: SalesPeriod;
  isPremium: boolean;
  onSelect: (period: SalesPeriod) => void;
}) {
  const id = useId();

  return (
    <div className='flex flex-col gap-3'>
      <span id={id} className='text-sm leading-snug font-medium'>
        Period
      </span>
      <div role='group' aria-labelledby={id} className='flex gap-2'>
        {PERIODS.map(({ value, label }) => {
          const isLocked = !isPremium && value !== FREE_PERIOD;
          return (
            <Button
              key={value}
              variant={value === period ? 'default' : 'outline'}
              aria-pressed={value === period}
              aria-label={isLocked ? `${label}, Premium` : undefined}
              onClick={() => onSelect(value)}
            >
              {label}
              {isLocked && <IconLock data-icon='inline-end' />}
            </Button>
          );
        })}
      </div>
    </div>
  );
}

function EmptyBox({ children }: { children: ReactNode }) {
  return (
    <div className='flex min-h-48 flex-col items-center justify-center gap-3 rounded-xl border border-dashed p-6 text-center text-sm text-muted-foreground'>
      {children}
    </div>
  );
}

function Results({ data }: { data: TransactionHistoryResponse }) {
  return (
    <>
      <div className='grid gap-6 lg:grid-cols-[minmax(0,2fr)_minmax(0,1fr)]'>
        <Card>
          <CardHeader>
            <CardTitle>Median price per month</CardTitle>
          </CardHeader>
          <CardContent>
            <MedianChart months={data.months} />
          </CardContent>
        </Card>
        <Card>
          <CardHeader>
            <CardTitle>Summary</CardTitle>
          </CardHeader>
          <CardContent>
            <Summary summary={data.summary} />
          </CardContent>
        </Card>
      </div>
      <Card>
        <CardHeader>
          <CardTitle>Transactions</CardTitle>
        </CardHeader>
        <CardContent>
          <SalesTable sales={data.sales} showFlatType />
        </CardContent>
      </Card>
    </>
  );
}

const CHART_CONFIG = { median_price: { label: 'Median price', color: 'var(--primary)' } } satisfies ChartConfig;

function MedianChart({ months }: { months: MonthlyMedian[] }) {
  return (
    <ChartContainer config={CHART_CONFIG} className='aspect-auto h-64 w-full'>
      <LineChart accessibilityLayer data={months} margin={{ top: 8, right: 24, bottom: 0, left: 0 }}>
        <CartesianGrid vertical={false} />
        <XAxis
          dataKey='month'
          tickLine={false}
          axisLine={false}
          tickMargin={8}
          minTickGap={16}
          tickFormatter={formatShortMonth}
        />
        <YAxis
          width={64}
          tickLine={false}
          axisLine={false}
          domain={['auto', 'auto']}
          tickFormatter={formatCompactPrice}
        />
        <ChartTooltip
          content={
            <ChartTooltipContent
              labelFormatter={(_label, [item]) => formatMonth((item.payload as MonthlyMedian).month)}
              formatter={(value, _name, item) => {
                const { sale_count } = item.payload as MonthlyMedian;
                return `Median ${formatPrice(Number(value))} of ${sale_count} ${sale_count === 1 ? 'sale' : 'sales'}`;
              }}
            />
          }
        />
        <Line
          dataKey='median_price'
          type='linear'
          stroke='var(--color-median_price)'
          strokeWidth={2}
          dot={{ r: 4, fill: 'var(--color-median_price)', stroke: 'var(--card)', strokeWidth: 2 }}
          activeDot={{ r: 6 }}
          connectNulls={false}
          isAnimationActive={false}
        />
      </LineChart>
    </ChartContainer>
  );
}

function Summary({ summary }: { summary: SalesSummary }) {
  const figures = [
    { label: 'Sales found', value: summary.sale_count },
    { label: 'Median price', value: summary.median_price === null ? '-' : formatPrice(summary.median_price) },
    { label: 'Lowest', value: summary.lowest_price === null ? '-' : formatPrice(summary.lowest_price) },
    { label: 'Highest', value: summary.highest_price === null ? '-' : formatPrice(summary.highest_price) },
  ];

  return (
    <dl className='flex flex-col divide-y'>
      {figures.map(({ label, value }) => (
        <div key={label} className='flex items-center justify-between py-3'>
          <dt className='text-muted-foreground'>{label}</dt>
          <dd className='font-heading text-base font-semibold'>{value}</dd>
        </div>
      ))}
    </dl>
  );
}
