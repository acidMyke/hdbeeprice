import type { ComponentType, ReactNode } from 'react';

import type { LookupCategory } from '@/api/generated/zod';
import { Button } from '@/components/ui/button';
import { Field, FieldError, FieldTitle } from '@/components/ui/field';
import { Skeleton } from '@/components/ui/skeleton';
import { useFieldContext } from '@/hooks/form-context';
import { useLookupOptions } from '@/hooks/lookup';

import { CheckboxGroupField } from './checkbox-group-field';
import { ChipsField } from './chips-field';
import { RadioGroupField } from './radio-group-field';
import { SelectField } from './select-field';
import type { SelectOption } from './select-field';

type OptionFieldProps = {
  label: ReactNode;
  options: ReadonlyArray<SelectOption>;
};

export type LookupFieldProps<TProps extends OptionFieldProps> = Omit<TProps, 'options'> & {
  label: ReactNode;
  category: LookupCategory;
};

type LookupLoadStateProps = {
  isFetching: boolean;
  onRetry: () => unknown;
};

function LookupLoadState({ isFetching, onRetry }: LookupLoadStateProps) {
  if (isFetching) {
    return <Skeleton className='h-5 w-full max-w-md' />;
  }

  return (
    <div className='flex flex-wrap items-center gap-3'>
      <FieldError>Could not load the options.</FieldError>
      <Button type='button' size='sm' variant='outline' onClick={() => void onRetry()}>
        Try again
      </Button>
    </div>
  );
}

function withLookup<TProps extends OptionFieldProps>(OptionField: ComponentType<TProps>) {
  return function LookupField({ category, ...props }: LookupFieldProps<TProps>) {
    const field = useFieldContext<string | string[] | null>();
    const { options, isFetching, refetch } = useLookupOptions(category, field.state.value);

    if (!options) {
      return (
        <Field>
          <FieldTitle>{props.label}</FieldTitle>
          <LookupLoadState isFetching={isFetching} onRetry={refetch} />
        </Field>
      );
    }

    return <OptionField {...({ ...props, options } as unknown as TProps)} />;
  };
}

export const LookupSelectField = withLookup(SelectField<string>);
export const LookupRadioGroupField = withLookup(RadioGroupField<string>);
export const LookupCheckboxGroupField = withLookup(CheckboxGroupField<string>);
export const LookupChipsField = withLookup(ChipsField<string>);
