import { useSelector } from '@tanstack/react-form';
import { keepPreviousData, useQuery, useQueryClient } from '@tanstack/react-query';
import type { UseMutationResult } from '@tanstack/react-query';
import { useEffect, useRef, useState } from 'react';
import type { ReactNode } from 'react';

import {
  getGetMarketApiMarketBlocksLookupQueryOptions,
  useGetMarketApiMarketBlocksSearch,
  useGetPredictApiPredictOptions,
} from '@/api/generated/client';
import type {
  PostPredictApiPredictMutationError,
  PostPredictApiPredictMutationVariables,
} from '@/api/generated/client';
import type { EstimateOptions, EstimateResponse } from '@/api/generated/zod';
import { setApiFieldErrors } from '@/components/fields/form-error';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { FieldError } from '@/components/ui/field';
import { Skeleton } from '@/components/ui/skeleton';
import { useAppForm } from '@/hooks/form';
import { getApiErrorMessage } from '@/lib/api-error';
import { formatBlockAddress } from '@/lib/format';
import { toTitleCase } from '@/lib/utils';

const POSTAL_CODE_LENGTH = 6;
const MIN_SEARCH_LENGTH = 2;
const SEARCH_DELAY_MS = 300;
const NOT_SURE = 'not_sure';
const FIELD_COUNT = 6;

const getBlockQueryOptions = (postalCode: string) =>
  getGetMarketApiMarketBlocksLookupQueryOptions({ postal_code: postalCode }, { query: { staleTime: 'static' } });

const isSearchable = (digits: string) => digits.length >= MIN_SEARCH_LENGTH && digits.length < POSTAL_CODE_LENGTH;

const isStoreyInBlock = (storeyRange: string, highestFloor: number | null | undefined) =>
  highestFloor == null || Number.parseInt(storeyRange, 10) <= highestFloor;

export const isEstimateRefusal = (error: PostPredictApiPredictMutationError | null) => error?.status === 422;

export type EstimateFormProps = {
  estimate: UseMutationResult<
    EstimateResponse,
    PostPredictApiPredictMutationError,
    PostPredictApiPredictMutationVariables
  >;
};

export function EstimateForm({ estimate }: EstimateFormProps) {
  const { data: options, error, isFetching, refetch } = useGetPredictApiPredictOptions();

  let content: ReactNode;
  if (options) {
    content = <EstimateFormFields estimate={estimate} options={options} />;
  } else if (isFetching) {
    content = Array.from({ length: FIELD_COUNT }, (_, index) => (
      <div key={index} className='flex flex-col gap-3'>
        <Skeleton className='h-4 w-28' />
        <Skeleton className='h-9 w-full' />
      </div>
    ));
  } else if (error?.status === 503) {
    content = <p role='alert'>Price estimates are unavailable right now</p>;
  } else {
    content = (
      <div className='flex flex-wrap items-center gap-3'>
        <FieldError>Could not load the form.</FieldError>
        <Button type='button' size='sm' variant='outline' onClick={() => void refetch()}>
          Try again
        </Button>
      </div>
    );
  }

  return (
    <Card className='h-fit shadow-sm lg:sticky lg:top-20'>
      <CardHeader>
        <CardTitle className='font-heading text-lg font-semibold'>Flat details</CardTitle>
        <CardDescription>Flat model and lease commence year are optional.</CardDescription>
      </CardHeader>
      <CardContent className='gap-4'>{content}</CardContent>
    </Card>
  );
}

function EstimateFormFields({ estimate, options }: EstimateFormProps & { options: EstimateOptions }) {
  const queryClient = useQueryClient();
  const { floor_area_sqm: areaLimits, lease_commence_year: yearLimits } = options;

  const form = useAppForm({
    defaultValues: {
      postal_code: '',
      flat_type: null as string | null,
      flat_model: NOT_SURE,
      storey_range: null as string | null,
      floor_area_sqm: null as number | null,
      lease_commence_year: null as number | null,
    },
    canSubmitWhenInvalid: true,
    onSubmit: async ({ value, formApi }) => {
      const { flat_type, flat_model, storey_range, floor_area_sqm } = value;
      if (flat_type === null || storey_range === null || floor_area_sqm === null) return;

      try {
        await estimate.mutateAsync({
          data: {
            ...value,
            flat_type,
            flat_model: flat_model === NOT_SURE ? null : flat_model,
            storey_range,
            floor_area_sqm,
          },
        });
      } catch (error) {
        setApiFieldErrors(formApi, error);
      }
    },
  });

  const postalCode = useSelector(form.store, state => state.values.postal_code);
  const { data: block, isFetching: isFindingBlock } = useQuery({
    ...getBlockQueryOptions(postalCode),
    enabled: postalCode.length === POSTAL_CODE_LENGTH,
  });
  const highestFloor = block?.max_floor_lvl;

  const searchTimer = useRef<number>(undefined);
  const [searchText, setSearchText] = useState('');
  const search = useGetMarketApiMarketBlocksSearch(
    { q: searchText },
    { query: { enabled: isSearchable(searchText), placeholderData: keepPreviousData } },
  );
  const matchingBlocks = isSearchable(postalCode)
    ? (search.data?.items.filter(item => item.postal_code.startsWith(postalCode)) ?? [])
    : [];

  let searchMessage: string | undefined;
  if (postalCode.length < MIN_SEARCH_LENGTH) {
    searchMessage = `Type at least ${MIN_SEARCH_LENGTH} digits`;
  } else if (isSearchable(postalCode)) {
    searchMessage = search.error ? getApiErrorMessage(search.error) : 'No HDB block starts with these digits';
  }

  const flatType = useSelector(form.store, state => state.values.flat_type);
  const commonFlatModel = flatType === null ? undefined : block?.common_flat_models[flatType];
  const suggestedFlatModel =
    commonFlatModel && options.flat_models.includes(commonFlatModel) ? commonFlatModel : NOT_SURE;

  useEffect(() => {
    if (!form.getFieldMeta('flat_model')?.isDirty) {
      form.setFieldValue('flat_model', suggestedFlatModel, { dontUpdateMeta: true });
    }
  }, [block, flatType, form, suggestedFlatModel]);

  useEffect(() => {
    if (!block) return;

    if (!form.getFieldMeta('lease_commence_year')?.isDirty) {
      form.setFieldValue('lease_commence_year', block.lease_commence_year, { dontUpdateMeta: true });
    }

    const [onlyFlatType, ...otherFlatTypes] = block.flat_types;
    if (
      form.getFieldValue('flat_type') === null &&
      otherFlatTypes.length === 0 &&
      options.flat_types.includes(onlyFlatType)
    ) {
      form.setFieldValue('flat_type', onlyFlatType, { dontUpdateMeta: true });
    }

    const storeyRange = form.getFieldValue('storey_range');
    if (storeyRange !== null && !isStoreyInBlock(storeyRange, block.max_floor_lvl)) {
      form.setFieldValue('storey_range', null, { dontUpdateMeta: true });
    }
  }, [block, form, options.flat_types]);

  const findPostalCodeError = async (value: string) => {
    if (value.length !== POSTAL_CODE_LENGTH) return undefined;
    try {
      await queryClient.query(getBlockQueryOptions(value));
      return undefined;
    } catch (error) {
      return getApiErrorMessage(error);
    }
  };

  return (
    <form
      className='flex flex-col gap-4'
      noValidate
      onSubmit={event => {
        event.preventDefault();
        void form.handleSubmit();
      }}
    >
      <form.AppField
        name='postal_code'
        validators={{
          onChangeAsync: ({ value }) => findPostalCodeError(value),
          onSubmit: ({ value }) =>
            value.length === POSTAL_CODE_LENGTH ? undefined : `Enter a postal code of ${POSTAL_CODE_LENGTH} digits`,
        }}
        children={field => (
          <field.ComboboxField
            label='Postal Code'
            placeholder='e.g. 560123'
            inputMode='numeric'
            formatInput={text => text.replace(/\D/g, '').slice(0, POSTAL_CODE_LENGTH)}
            options={matchingBlocks.map(item => ({
              value: item.postal_code,
              label: (
                <span className='flex flex-col'>
                  {item.postal_code}
                  <span className='text-muted-foreground'>{formatBlockAddress(item)}</span>
                </span>
              ),
            }))}
            isLoading={isSearchable(postalCode) && (searchText !== postalCode || search.isFetching)}
            emptyMessage={searchMessage}
            listHint={search.data?.has_more && 'Keep typing to narrow the list'}
            onInputChange={text => {
              window.clearTimeout(searchTimer.current);
              searchTimer.current = window.setTimeout(setSearchText, SEARCH_DELAY_MS, text);
            }}
            description={block ? formatBlockAddress(block) : isFindingBlock && 'Looking up the block...'}
          />
        )}
      />
      <form.AppField
        name='flat_type'
        validators={{ onSubmit: ({ value }) => (value === null ? 'Select a flat type' : undefined) }}
        children={field => (
          <field.SelectField
            label='Flat type'
            placeholder='Select a flat type'
            options={options.flat_types.map(type => ({ value: type, label: toTitleCase(type) }))}
            description={
              block &&
              block.flat_types.length > 0 &&
              `Sold in this block: ${block.flat_types.map(toTitleCase).join(', ')}`
            }
          />
        )}
      />
      <form.AppField
        name='flat_model'
        children={field => (
          <field.SelectField
            label='Flat model'
            options={[
              { value: NOT_SURE, label: 'Not sure' },
              ...options.flat_models.map(model => ({ value: model, label: model })),
            ]}
          />
        )}
      />
      <form.AppField
        name='storey_range'
        validators={{ onSubmit: ({ value }) => (value === null ? 'Select a storey range' : undefined) }}
        children={field => (
          <field.SelectField
            label='Storey range'
            placeholder='Select a storey range'
            options={options.storey_ranges
              .filter(range => isStoreyInBlock(range, highestFloor))
              .map(range => ({ value: range, label: range.toLowerCase() }))}
          />
        )}
      />
      <form.AppField
        name='floor_area_sqm'
        validators={{
          onSubmit: ({ value }) => {
            if (value === null) return 'Enter the floor area';
            return value < areaLimits.min || value > areaLimits.max
              ? `Enter a floor area between ${areaLimits.min} and ${areaLimits.max} sqm`
              : undefined;
          },
        }}
        children={field => (
          <field.NumberField
            label='Floor area (sqm)'
            placeholder='e.g. 92'
            min={areaLimits.min}
            max={areaLimits.max}
            step='any'
          />
        )}
      />
      <form.AppField
        name='lease_commence_year'
        validators={{
          onSubmit: ({ value }) =>
            value !== null && (!Number.isInteger(value) || value < yearLimits.min || value > yearLimits.max)
              ? `Enter a lease commence year between ${yearLimits.min} and ${yearLimits.max}`
              : undefined,
        }}
        children={field => (
          <field.NumberField
            label='Lease commence year'
            description='The year the flat’s 99-year lease began.'
            placeholder='e.g. 1995'
            min={yearLimits.min}
            max={yearLimits.max}
            step={1}
          />
        )}
      />
      <form.AppForm>
        {isEstimateRefusal(estimate.error) && <form.FormError error={estimate.error} />}
        <form.SubmitButton size='lg' pendingLabel='Predicting...'>
          Predict price
        </form.SubmitButton>
      </form.AppForm>
    </form>
  );
}
