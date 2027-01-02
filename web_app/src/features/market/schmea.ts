import * as z from 'zod/mini';

import { SalesPeriod } from '@/api/generated/zod';

const SearchText = z.pipe(
  z.union([z.string(), z.number()]),
  z.transform(value => String(value) || undefined),
);

export const TransactionFilters = z.object({
  street: z.catch(z.optional(SearchText), undefined),
  block: z.catch(z.optional(SearchText), undefined),
  flat_type: z.catch(z.optional(SearchText), undefined),
  period: z.catch(z.optional(SalesPeriod), undefined),
});

export type TransactionFilters = z.output<typeof TransactionFilters>;
