import { Tooltip, TooltipContent, TooltipProvider, TooltipTrigger } from '@/components/ui/tooltip';
import { formatPrice } from '@/lib/format';

const MAX_BARS = 8;
const BAR_WIDTHS = [5, 10, 20, 25, 50, 100, 200, 250, 500].map(thousands => thousands * 1000);

function groupPrices(prices: number[], estimate: number) {
  const lowest = Math.min(...prices, estimate);
  const highest = Math.max(...prices, estimate);
  const countBars = (width: number) => Math.floor(highest / width) - Math.floor(lowest / width) + 1;

  const width = BAR_WIDTHS.find(barWidth => countBars(barWidth) <= MAX_BARS) ?? BAR_WIDTHS[BAR_WIDTHS.length - 1];
  const start = Math.floor(lowest / width) * width;
  const counts = Array.from({ length: countBars(width) }, () => 0);
  for (const price of prices) counts[Math.floor((price - start) / width)] += 1;

  return { start, width, counts, end: start + counts.length * width };
}

type PriceSpreadProps = {
  prices: number[];
  median: number;
  estimate: number;
};

export function PriceSpread({ prices, median, estimate }: PriceSpreadProps) {
  const { start, width, counts, end } = groupPrices(prices, estimate);
  const highestCount = Math.max(...counts);
  const position = (price: number) => `${((price - start) / (end - start)) * 100}%`;

  return (
    <div className='flex flex-col gap-2 text-xs text-muted-foreground'>
      <div
        role='group'
        aria-label={`Prices of ${prices.length} sales from ${formatPrice(Math.min(...prices))} to ${formatPrice(Math.max(...prices))}`}
        className='relative h-24 border-b'
      >
        <TooltipProvider>
          <div className='flex h-full items-end gap-0.5'>
            {counts.map((count, index) => {
              const from = start + index * width;
              return (
                <Tooltip key={from}>
                  <TooltipTrigger render={<div className='flex h-full flex-1 items-end' />}>
                    <div
                      className='w-full rounded-t-sm bg-primary/35'
                      style={{ height: `${(count / highestCount) * 100}%` }}
                    />
                  </TooltipTrigger>
                  <TooltipContent>
                    {formatPrice(from)} to {formatPrice(from + width)}: {count} {count === 1 ? 'sale' : 'sales'}
                  </TooltipContent>
                </Tooltip>
              );
            })}
          </div>
        </TooltipProvider>
        <span
          className='pointer-events-none absolute inset-y-0 border-l-2 border-primary'
          style={{ left: position(estimate) }}
        />
        <span
          className='pointer-events-none absolute inset-y-0 border-l-2 border-dashed border-foreground'
          style={{ left: position(median) }}
        />
      </div>
      <div className='flex justify-between'>
        <span>{formatPrice(start)}</span>
        <span>{formatPrice(end)}</span>
      </div>
      <div className='flex flex-wrap gap-x-4 gap-y-1'>
        <span className='flex items-center gap-1.5'>
          <span className='h-4 border-l-2 border-dashed border-foreground' />
          Median
        </span>
        <span className='flex items-center gap-1.5'>
          <span className='h-4 border-l-2 border-primary' />
          Your estimate
        </span>
      </div>
    </div>
  );
}
