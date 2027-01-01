import { getGetLookupApiLookupCategoryMockHandler as mockLookup } from '@/api/generated/msw/lookup/lookup.msw';
import type { LookupCategory, LookupValueResponse } from '@/api/generated/zod';
import type { UserProfileResponse } from '@/api/generated/zod/user';

const LOOKUPS: Partial<Record<LookupCategory, LookupValueResponse[]>> = {
  household_type: [
    { code: 'single', label: 'Single', is_active: true },
    { code: 'family_with_children', label: 'Family with children', is_active: true },
  ],
  user_goal: [
    { code: 'buy', label: 'Buy a flat', is_active: true },
    { code: 'sell', label: 'Sell my flat', is_active: true },
  ],
  profile_limit: [
    { code: 'max_preferred_towns', label: '3', is_active: true },
    { code: 'min_budget', label: '100000', is_active: true },
    { code: 'max_budget', label: '2000000', is_active: true },
  ],
};

export const profileLookupHandler = mockLookup(({ params }) => LOOKUPS[params.category as LookupCategory] ?? []);

export const SAMPLE_PROFILE: UserProfileResponse = {
  preferred_towns: ['BEDOK', 'BISHAN'],
  near_school: true,
  household_type: 'family_with_children',
  budget_min: 400_000,
  budget_max: 650_000,
  goal: 'buy',
};
