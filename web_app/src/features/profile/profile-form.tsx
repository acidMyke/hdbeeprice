import type { ReactNode } from 'react';
import { toast } from 'sonner';

import {
  invalidateGetAuthApiAuthMe,
  usePutUserApiUserProfile,
  useSetGetUserApiUserProfileQueryData,
} from '@/api/generated/client';
import type { UserProfileResponse } from '@/api/generated/zod/user';
import { setApiFieldErrors } from '@/components/fields/form-error';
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
type SchoolChoice = (typeof SCHOOL_OPTIONS)[number]['value'];

const toSchoolChoice = (nearSchool?: boolean | null): SchoolChoice | null =>
  nearSchool == null ? null : nearSchool ? 'near' : 'any';
const fromSchoolChoice = (choice: SchoolChoice | null) => (choice === null ? null : choice === 'near');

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
      preferred_towns: (profile?.preferred_towns ?? []).filter(isTown),
      near_school: toSchoolChoice(profile?.near_school),
      household_type: profile?.household_type ?? (null as string | null),
      budget_min: toBudgetValue(profile?.budget_min),
      budget_max: toBudgetValue(profile?.budget_max),
      goal: profile?.goal ?? (null as string | null),
    },
    onSubmit: async ({ value, formApi }) => {
      try {
        const saved = await saveMutation.mutateAsync({
          data: {
            preferred_towns: value.preferred_towns,
            near_school: fromSchoolChoice(value.near_school),
            household_type: value.household_type,
            budget_min: fromBudgetValue(value.budget_min),
            budget_max: fromBudgetValue(value.budget_max),
            goal: value.goal,
          },
        });
        setProfileData(saved);
        await invalidateGetAuthApiAuthMe(queryClient);
      } catch (error) {
        console.error(error);
        setApiFieldErrors(formApi, error);
        toast.error('Could not save your answers');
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
              name='preferred_towns'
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
              name='near_school'
              children={field => (
                <field.RadioGroupField label='Do you want to be near a school?' options={SCHOOL_OPTIONS} />
              )}
            />
            <form.AppField
              name='household_type'
              children={field => <field.LookupRadioGroupField label='Household type' category='household_type' />}
            />
            <FieldSet>
              <FieldLegend variant='label'>Budget</FieldLegend>
              <div className='flex max-w-md items-start gap-4'>
                <form.AppField
                  name='budget_min'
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
                  name='budget_max'
                  validators={{
                    onChangeListenTo: ['budget_min'],
                    onChange: ({ value, fieldApi }) => {
                      const min = fromBudgetValue(fieldApi.form.getFieldValue('budget_min'));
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
