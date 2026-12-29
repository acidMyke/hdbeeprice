import { noop } from '@tanstack/react-query';

import type { LookupCategory } from '@/api/generated/zod';
import { lookupQueryOptions } from '@/hooks/lookup';
import { queryClient } from '@/lib/query';

const PROFILE_CATEGORIES: LookupCategory[] = ['household_type', 'user_goal', 'profile_limit'];

/** Loads the options of the profile form. Never throws: the fields show their own error. */
export const prefetchProfileOptions = () =>
  Promise.all(PROFILE_CATEGORIES.map(category => queryClient.query(lookupQueryOptions(category)).catch(noop)));
