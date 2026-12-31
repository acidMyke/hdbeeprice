import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { useAppForm } from '@/hooks/form';
import { CURRENT_YEAR, EARLIEST_LEASE_YEAR, FLAT_TYPE_OPTIONS, STOREY_RANGE_OPTIONS } from '@/lib/hdb';
import type { FlatType } from '@/lib/hdb';
import { TOWN_OPTIONS } from '@/lib/towns';
import type { Town } from '@/lib/towns';

import type { EstimateInput } from './types';

export type EstimateFormProps = {
  town?: Town;
  onSubmit: (input: EstimateInput) => Promise<void>;
};

export function EstimateForm({ town, onSubmit }: EstimateFormProps) {
  const form = useAppForm({
    defaultValues: {
      town: town ?? (null as Town | null),
      flatType: null as FlatType | null,
      floorAreaSqm: null as number | null,
      storeyRange: null as string | null,
      leaseStartYear: null as number | null,
    },
    onSubmit: async ({ value }) => {
      if (
        value.town === null ||
        value.flatType === null ||
        value.floorAreaSqm === null ||
        value.storeyRange === null ||
        value.leaseStartYear === null
      ) {
        return;
      }
      await onSubmit({
        town: value.town,
        flatType: value.flatType,
        floorAreaSqm: value.floorAreaSqm,
        storeyRange: value.storeyRange,
        leaseStartYear: value.leaseStartYear,
      });
    },
  });

  return (
    <Card className='h-fit shadow-sm lg:sticky lg:top-20'>
      <CardHeader>
        <CardTitle className='font-heading text-lg font-semibold'>Flat details</CardTitle>
        <CardDescription>All fields are required.</CardDescription>
      </CardHeader>
      <CardContent>
        <form
          className='flex flex-col gap-4'
          noValidate
          onSubmit={event => {
            event.preventDefault();
            void form.handleSubmit();
          }}
        >
          <form.AppField
            name='town'
            validators={{ onSubmit: ({ value }) => (value === null ? 'Select a town' : undefined) }}
            children={field => <field.SelectField label='Town' placeholder='Select a town' options={TOWN_OPTIONS} />}
          />
          <form.AppField
            name='flatType'
            validators={{ onSubmit: ({ value }) => (value === null ? 'Select a flat type' : undefined) }}
            children={field => (
              <field.SelectField label='Flat type' placeholder='Select a flat type' options={FLAT_TYPE_OPTIONS} />
            )}
          />
          <form.AppField
            name='floorAreaSqm'
            validators={{
              onSubmit: ({ value }) => {
                if (value === null) return 'Enter the floor area';
                if (value < 20 || value > 300) return 'Enter a floor area between 20 and 300 sqm';
                return undefined;
              },
            }}
            children={field => <field.NumberField label='Floor area (sqm)' placeholder='e.g. 92' min={20} max={300} />}
          />
          <form.AppField
            name='storeyRange'
            validators={{ onSubmit: ({ value }) => (value === null ? 'Select a storey range' : undefined) }}
            children={field => (
              <field.SelectField
                label='Storey range'
                placeholder='Select a storey range'
                options={STOREY_RANGE_OPTIONS}
              />
            )}
          />
          <form.AppField
            name='leaseStartYear'
            validators={{
              onSubmit: ({ value }) => {
                if (value === null) return 'Enter the lease start year';
                if (!Number.isInteger(value) || value < EARLIEST_LEASE_YEAR || value > CURRENT_YEAR) {
                  return `Enter a year between ${EARLIEST_LEASE_YEAR} and ${CURRENT_YEAR}`;
                }
                return undefined;
              },
            }}
            children={field => (
              <field.NumberField
                label='Lease start year'
                description='The year the flat’s 99-year lease began.'
                placeholder='e.g. 1995'
                min={EARLIEST_LEASE_YEAR}
                max={CURRENT_YEAR}
                step={1}
              />
            )}
          />
          <form.AppForm>
            <form.SubmitButton size='lg' pendingLabel='Predicting...'>
              Predict Price
            </form.SubmitButton>
          </form.AppForm>
        </form>
      </CardContent>
    </Card>
  );
}
