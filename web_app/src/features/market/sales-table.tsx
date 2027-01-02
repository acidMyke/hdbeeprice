import { IconArrowDown, IconArrowUp, IconSelector } from '@tabler/icons-react';
import { useMemo, useState } from 'react';

import type { Sale } from '@/api/generated/zod';
import { Button } from '@/components/ui/button';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { formatPrice } from '@/lib/format';
import { toTitleCase } from '@/lib/utils';

const FIRST_ROWS = 10;
const MORE_ROWS = 50;

type SortKey = 'month' | 'floor_area_sqm' | 'resale_price';
type Sort = { key: SortKey; direction: 'asc' | 'desc' };

const compareSales = (a: Sale, b: Sale, key: SortKey) =>
  key === 'month' ? a.month.localeCompare(b.month) : a[key] - b[key];

export function SalesTable({ sales, showFlatType = false }: { sales: Sale[]; showFlatType?: boolean }) {
  const [sort, setSort] = useState<Sort>({ key: 'month', direction: 'desc' });
  const [rowLimit, setRowLimit] = useState(FIRST_ROWS);

  const sortedSales = useMemo(() => {
    const factor = sort.direction === 'asc' ? 1 : -1;
    return [...sales].sort((a, b) => compareSales(a, b, sort.key) * factor);
  }, [sales, sort]);
  const shownSales = sortedSales.slice(0, rowLimit);

  const toggleSort = (key: SortKey) =>
    setSort(current =>
      current.key === key
        ? { key, direction: current.direction === 'asc' ? 'desc' : 'asc' }
        : { key, direction: key === 'month' ? 'desc' : 'asc' },
    );

  return (
    <div className='flex flex-col gap-3'>
      <Table>
        <TableHeader>
          <TableRow>
            <SortableHead label='Month' sortKey='month' sort={sort} onSort={toggleSort} />
            <TableHead>Block / Street</TableHead>
            {showFlatType && <TableHead>Flat type</TableHead>}
            <TableHead>Storey</TableHead>
            <SortableHead label='Floor area' sortKey='floor_area_sqm' sort={sort} onSort={toggleSort} align='right' />
            <SortableHead label='Price' sortKey='resale_price' sort={sort} onSort={toggleSort} align='right' />
          </TableRow>
        </TableHeader>
        <TableBody>
          {shownSales.map(sale => (
            <TableRow key={sale.id}>
              <TableCell>{sale.month}</TableCell>
              <TableCell>
                {sale.block} {toTitleCase(sale.street_name)}
              </TableCell>
              {showFlatType && <TableCell>{toTitleCase(sale.flat_type)}</TableCell>}
              <TableCell>{sale.storey_range.toLowerCase()}</TableCell>
              <TableCell className='text-right'>{sale.floor_area_sqm} sqm</TableCell>
              <TableCell className='text-right'>{formatPrice(sale.resale_price)}</TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
      {shownSales.length < sales.length && (
        <div className='flex items-center justify-center gap-3 text-sm text-muted-foreground'>
          Showing {shownSales.length} of {sales.length}
          <Button type='button' size='sm' variant='outline' onClick={() => setRowLimit(limit => limit + MORE_ROWS)}>
            Show more
          </Button>
        </div>
      )}
    </div>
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
