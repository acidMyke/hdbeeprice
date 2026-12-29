import { IconArrowRight, IconMapPin } from '@tabler/icons-react';
import { Link } from '@tanstack/react-router';

import type { UserProfileResponse } from '@/api/generated/zod/user';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { useLookupLabel } from '@/hooks/lookup';
import { isTown } from '@/lib/towns';
import { formatDollars, toTitleCase } from '@/lib/utils';

const DEFAULT_GOAL_MESSAGE = 'Explore resale prices in your preferred towns.';
// By lookup code, goals without a message here use the default
const GOAL_MESSAGES: Partial<Record<string, string>> = {
  buy: 'Check whether an asking price in your preferred towns is reasonable before you view or negotiate.',
  sell: 'Find out what a flat could sell for in your preferred towns.',
};

function describeBudget({ budget_min: min, budget_max: max }: UserProfileResponse) {
  if (min != null && max != null) return `${formatDollars(min)} to ${formatDollars(max)}`;
  if (min != null) return `From ${formatDollars(min)}`;
  if (max != null) return `Up to ${formatDollars(max)}`;
  return null;
}

type ProfileHighlightsProps = {
  username?: string | null;
  profile: UserProfileResponse;
};

/** Top of the home page for users who completed their profile. */
export function ProfileHighlights({ username, profile }: ProfileHighlightsProps) {
  const householdType = useLookupLabel('household_type', profile.household_type);
  const towns = profile.preferred_towns.filter(isTown);
  const preferences = [
    householdType,
    describeBudget(profile),
    profile.near_school && 'Primary school within 1 km',
  ].filter(Boolean);

  return (
    <section className='border-b bg-linear-to-b from-primary/10 via-primary/5 to-background'>
      <div className='mx-auto flex w-full max-w-6xl flex-col gap-8 px-4 py-12 sm:px-6'>
        <div className='flex flex-col gap-3'>
          <h1 className='font-heading text-3xl font-semibold tracking-tight sm:text-4xl'>
            {username ? `Welcome, ${username}` : 'Welcome'}
          </h1>
          <p className='max-w-2xl text-muted-foreground'>
            {(profile.goal && GOAL_MESSAGES[profile.goal]) || DEFAULT_GOAL_MESSAGE}
          </p>
          <div className='flex flex-wrap items-center gap-2'>
            {preferences.map(preference => (
              <Badge key={preference as string} variant='outline'>
                {preference}
              </Badge>
            ))}
          </div>
        </div>
        {towns.length > 0 && (
          <div className='flex flex-col gap-4'>
            <h2 className='font-heading text-xl font-semibold'>Your towns</h2>
            <ul className='grid gap-4 sm:grid-cols-2 lg:grid-cols-3'>
              {towns.map(town => (
                <li key={town}>
                  <Card>
                    <CardHeader>
                      <CardTitle className='flex items-center gap-2'>
                        <IconMapPin className='size-5 text-primary' />
                        {toTitleCase(town)}
                      </CardTitle>
                    </CardHeader>
                    <CardContent>
                      <Button variant='outline' render={<Link to='/predict' search={{ town }} />} nativeButton={false}>
                        Estimate a price
                        <IconArrowRight data-icon='inline-end' />
                      </Button>
                    </CardContent>
                  </Card>
                </li>
              ))}
            </ul>
          </div>
        )}
      </div>
    </section>
  );
}
