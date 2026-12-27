import { useId } from 'react';
import type { ComponentProps, ReactNode } from 'react';

import { Field, FieldDescription, FieldError, FieldLabel, FieldLegend, FieldSet } from '@/components/ui/field';
import { RadioGroup, RadioGroupItem } from '@/components/ui/radio-group';
import { useFieldContext } from '@/hooks/form-context';

import { useFieldErrorState } from './field-errors';
import type { SelectOption } from './select-field';

export type RadioGroupFieldProps<TValue extends string> = Omit<
  ComponentProps<typeof RadioGroup>,
  'children' | 'id' | 'value' | 'defaultValue' | 'onValueChange' | 'onBlur'
> & {
  label: ReactNode;
  description?: ReactNode;
  options: ReadonlyArray<SelectOption<TValue>>;
};

export function RadioGroupField<TValue extends string>({
  label,
  description,
  options,
  ...radioGroupProps
}: RadioGroupFieldProps<TValue>) {
  const field = useFieldContext<TValue | null>();
  const id = useId();
  const { isInvalid, errors } = useFieldErrorState(field);

  return (
    <FieldSet>
      <FieldLegend id={`${id}-legend`} variant='label'>
        {label}
      </FieldLegend>
      {description && <FieldDescription>{description}</FieldDescription>}
      <RadioGroup
        className='flex flex-wrap gap-x-10'
        {...radioGroupProps}
        aria-labelledby={`${id}-legend`}
        value={field.state.value ?? null}
        onValueChange={value => field.handleChange(value as TValue)}
        onBlur={field.handleBlur}
        aria-invalid={isInvalid || undefined}
      >
        {options.map(option => (
          <Field key={option.value} orientation='horizontal' className='w-auto'>
            <RadioGroupItem id={`${id}-${option.value}`} value={option.value} aria-invalid={isInvalid || undefined} />
            <FieldLabel htmlFor={`${id}-${option.value}`} className='font-normal'>
              {option.label}
            </FieldLabel>
          </Field>
        ))}
      </RadioGroup>
      {isInvalid && <FieldError errors={errors} />}
    </FieldSet>
  );
}
