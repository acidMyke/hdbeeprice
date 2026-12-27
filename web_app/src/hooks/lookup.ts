import { useQuery } from '@tanstack/react-query';
import { useState } from 'react';

import { getGetLookupApiLookupCategoryQueryOptions } from '@/api/generated/client';
import type { LookupCategory, LookupValueResponse } from '@/api/generated/zod';

const LOOKUP_STALE_TIME = 60 * 60 * 1000;

type Selected = string | readonly string[] | null | undefined;

const toCodes = (selected: Selected) => [selected ?? []].flat();

export function lookupQueryOptions(category: LookupCategory) {
  return getGetLookupApiLookupCategoryQueryOptions(category, { query: { staleTime: LOOKUP_STALE_TIME } });
}

export function toLookupOptions(values: readonly LookupValueResponse[], keep: readonly string[] = []) {
  return values
    .filter(value => value.is_active || keep.includes(value.code))
    .map(value => ({ value: value.code, label: value.label }));
}

export function useLookupOptions(category: LookupCategory, selected?: Selected) {
  const [initialCodes] = useState(() => toCodes(selected));
  const { data, isFetching, refetch } = useQuery(lookupQueryOptions(category));

  return {
    options: data && toLookupOptions(data, [...initialCodes, ...toCodes(selected)]),
    isFetching,
    refetch,
  };
}

export function useLookupLabel(category: LookupCategory, code: string | null | undefined) {
  const { data } = useQuery(lookupQueryOptions(category));

  return data?.find(value => value.code === code)?.label;
}
