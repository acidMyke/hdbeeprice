import type { ReactNode } from 'react';
import { toast } from 'sonner';

import {
  invalidateGetAuthApiAuthMe,
  usePutUserApiUserProfile,
  useSetGetUserApiUserProfileQueryData,
} from '@/api/generated/client';
import type { UserProfileResponse } from '@/api/generated/zod/user';
import { Button } from '@/components/ui/button';
import { Card, CardContent } from '@/components/ui/card';
import { FieldError, FieldGroup, FieldLegend, FieldSet } from '@/components/ui/field';
import { Skeleton } from '@/components/ui/skeleton';
import { useAppForm } from '@/hooks/form';
import { queryClient } from '@/lib/query';
import { isTown, TOWN_OPTIONS } from '@/lib/towns';
import { formatDollars } from '@/lib/utils';

import { useProfileLimits } from './limits';
import type { ProfileLimits } from './limits';

const SCHOOL_OPTIONS = [
  { value: 'near', label: 'Yes, primary school within 1 km' },
  { value: 'any', label: 'No preference' },
] as const;

const BUDGET_STEP = 50_000;
const NO_LIMIT = 'any';

function getBudgetOptions({ minBudget, maxBudget }: ProfileLimits) {
  return Array.from({ length: Math.floor((maxBudget - minBudget) / BUDGET_STEP) + 1 }, (_, index) => {
    const amount = minBudget + index * BUDGET_STEP;
    return { value: String(amount), label: formatDollars(amount) };
  });
}

const toBudgetValue = (amount?: number | null) => (amount == null ? NO_LIMIT : String(amount));
const fromBudgetValue = (value: string) => (value === NO_LIMIT ? null : Number(value));

export type ProfileFormProps = {
  /** Saved answers to edit, leave out when the user has not completed the profile */
  profile?: UserProfileResponse;
  submitLabel: string;
  /** Shown before the submit button */
  secondaryAction?: ReactNode;
  onSaved?: () => any;
};

export function ProfileForm(props: ProfileFormProps) {
  const { limits, isFetching, refetch } = useProfileLimits();

  if (!limits) {
    return (
      <div className='flex flex-col gap-6'>
        <Card>
          <CardContent>
            {isFetching ? (
              <Skeleton className='h-5 w-full max-w-md' />
            ) : (
              <div className='flex flex-wrap items-center gap-3'>
                <FieldError>Could not load the form.</FieldError>
                <Button type='button' size='sm' variant='outline' onClick={() => void refetch()}>
                  Try again
                </Button>
              </div>
            )}
          </CardContent>
        </Card>
        <div className='flex flex-col sm:flex-row sm:justify-end'>{props.secondaryAction}</div>
      </div>
    );
  }

  return <LoadedProfileForm {...props} limits={limits} />;
}

function LoadedProfileForm({
  profile,
  submitLabel,
  secondaryAction,
  onSaved,
  limits,
}: ProfileFormProps & { limits: ProfileLimits }) {
  const budgetOptions = getBudgetOptions(limits);
  const setProfileData = useSetGetUserApiUserProfileQueryData();
  const saveMutation = usePutUserApiUserProfile();

  const form = useAppForm({
    defaultValues: {
      preferredTowns: (profile?.preferred_towns ?? []).filter(isTown),
      nearSchool: (profile?.near_school ? 'near' : 'any') as 'near' | 'any',
      householdType: profile?.household_type ?? (null as string | null),
      budgetMin: toBudgetValue(profile?.budget_min),
      budgetMax: toBudgetValue(profile?.budget_max),
      goal: profile?.goal ?? (null as string | null),
    },
    onSubmit: async ({ value }) => {
      if (value.householdType === null || value.goal === null) {
        return;
      }
      try {
        const saved = await saveMutation.mutateAsync({
          data: {
            preferred_towns: value.preferredTowns,
            near_school: value.nearSchool === 'near',
            household_type: value.householdType,
            budget_min: fromBudgetValue(value.budgetMin),
            budget_max: fromBudgetValue(value.budgetMax),
            goal: value.goal,
          },
        });
        setProfileData(saved);
        await invalidateGetAuthApiAuthMe(queryClient);
      } catch (error) {
        console.error(error);
        toast.error('Could not save your answers. Please try again.');
        return;
      }
      toast.success('Your preferences are saved');
      await onSaved?.();
    },
  });

  return (
    <form
      noValidate
      className='flex flex-col gap-6'
      onSubmit={event => {
        event.preventDefault();
        void form.handleSubmit();
      }}
    >
      <Card>
        <CardContent>
          <FieldGroup>
            <form.AppField
              name='preferredTowns'
              validators={{
                onChange: ({ value }) => (value.length === 0 ? 'Add at least one town' : undefined),
              }}
              children={field => (
                <field.ChipsField
                  label={`Preferred towns (up to ${limits.maxTowns})`}
                  addLabel='Add town'
                  options={TOWN_OPTIONS}
                  max={limits.maxTowns}
                />
              )}
            />
            <form.AppField
              name='nearSchool'
              children={field => (
                <field.RadioGroupField label='Do you want to be near a school?' options={SCHOOL_OPTIONS} />
              )}
            />
            <form.AppField
              name='householdType'
              validators={{ onChange: ({ value }) => (value === null ? 'Select your household type' : undefined) }}
              children={field => <field.LookupRadioGroupField label='Household type' category='household_type' />}
            />
            <FieldSet>
              <FieldLegend variant='label'>Budget</FieldLegend>
              <div className='flex max-w-md items-start gap-4'>
                <form.AppField
                  name='budgetMin'
                  children={field => (
                    <field.SelectField
                      label='Minimum budget'
                      labelClassName='sr-only'
                      options={[{ value: NO_LIMIT, label: 'No minimum' }, ...budgetOptions]}
                    />
                  )}
                />
                <span aria-hidden className='pt-2 text-sm'>
                  to
                </span>
                <form.AppField
                  name='budgetMax'
                  validators={{
                    onChangeListenTo: ['budgetMin'],
                    onChange: ({ value, fieldApi }) => {
                      const min = fromBudgetValue(fieldApi.form.getFieldValue('budgetMin'));
                      const max = fromBudgetValue(value);
                      return min !== null && max !== null && min > max
                        ? 'The maximum must be at least the minimum budget'
                        : undefined;
                    },
                  }}
                  children={field => (
                    <field.SelectField
                      label='Maximum budget'
                      labelClassName='sr-only'
                      options={[{ value: NO_LIMIT, label: 'No maximum' }, ...budgetOptions]}
                    />
                  )}
                />
              </div>
            </FieldSet>
            <form.AppField
              name='goal'
              validators={{ onChange: ({ value }) => (value === null ? 'Select what you are here to do' : undefined) }}
              children={field => <field.LookupRadioGroupField label='I am mainly here to' category='user_goal' />}
            />
          </FieldGroup>
        </CardContent>
      </Card>
      <div className='flex flex-col-reverse gap-3 sm:flex-row sm:justify-end'>
        {secondaryAction}
        <form.AppForm>
          <form.SubmitButton size='lg' className='sm:min-w-52' pendingLabel='Saving...'>
            {submitLabel}
          </form.SubmitButton>
        </form.AppForm>
      </div>
    </form>
  );
}
