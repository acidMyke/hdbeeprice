import { useQuery } from '@tanstack/react-query';

import { lookupQueryOptions } from '@/hooks/lookup';

export type ProfileLimits = {
  maxTowns: number;
  minBudget: number;
  maxBudget: number;
};

export function useProfileLimits() {
  const { data, isFetching, refetch } = useQuery(lookupQueryOptions('profile_limit'));
  const valueOf = (code: string) => Number(data?.find(setting => setting.code === code)?.label);

  const limits: ProfileLimits | undefined = data && {
    maxTowns: valueOf('max_preferred_towns'),
    minBudget: valueOf('min_budget'),
    maxBudget: valueOf('max_budget'),
  };
  return { limits, isFetching, refetch };
}
