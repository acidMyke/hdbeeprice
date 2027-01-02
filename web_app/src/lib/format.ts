import type { BlockSummary } from '@/api/generated/zod';
import { toTitleCase } from '@/lib/utils';

export const formatPrice = (value: number) =>
  new Intl.NumberFormat('en-SG', { style: 'currency', currency: 'SGD', maximumFractionDigits: 0 }).format(value);

export const formatCompactPrice = (value: number) =>
  new Intl.NumberFormat('en-SG', {
    style: 'currency',
    currency: 'SGD',
    notation: 'compact',
    maximumFractionDigits: 2,
  }).format(value);

const TIME_ZONE = 'Asia/Singapore';

export const formatDate = (date: string) =>
  new Intl.DateTimeFormat('en-SG', { dateStyle: 'medium', timeZone: TIME_ZONE }).format(new Date(date));

export const formatMonth = (date: string) =>
  new Intl.DateTimeFormat('en-SG', { month: 'long', year: 'numeric', timeZone: TIME_ZONE }).format(new Date(date));

export const formatShortMonth = (date: string) =>
  new Intl.DateTimeFormat('en-SG', { month: 'short', year: 'numeric', timeZone: TIME_ZONE }).format(new Date(date));

export const formatPlace = ({ block, street_name }: { block?: string | null; street_name: string }) =>
  block ? `Blk ${block} ${toTitleCase(street_name)}` : toTitleCase(street_name);

export const formatBlockAddress = ({
  block,
  street_name,
  town,
}: Pick<BlockSummary, 'block' | 'street_name' | 'town'>) =>
  `Blk ${block} ${toTitleCase(street_name)}, ${toTitleCase(town)}`;

export const median = (values: number[]) => {
  const sorted = [...values].sort((a, b) => a - b);
  const middle = Math.floor(sorted.length / 2);
  return sorted.length % 2 === 0 ? (sorted[middle - 1] + sorted[middle]) / 2 : sorted[middle];
};
