import { useId } from 'react';
import type { ComponentProps, ReactNode } from 'react';

import { Checkbox } from '@/components/ui/checkbox';
import { CheckboxGroup } from '@/components/ui/checkbox-group';
import { Field, FieldDescription, FieldError, FieldLabel, FieldLegend, FieldSet } from '@/components/ui/field';
import { useFieldContext } from '@/hooks/form-context';

import { useFieldErrorState } from './field-errors';
import type { SelectOption } from './select-field';

export type CheckboxGroupFieldProps<TValue extends string> = Omit<
  ComponentProps<typeof CheckboxGroup>,
  'children' | 'id' | 'value' | 'defaultValue' | 'allValues' | 'onValueChange' | 'onBlur'
> & {
  label: ReactNode;
  description?: ReactNode;
  options: ReadonlyArray<SelectOption<TValue>>;
};

export function CheckboxGroupField<TValue extends string>({
  label,
  description,
  options,
  ...checkboxGroupProps
}: CheckboxGroupFieldProps<TValue>) {
  const field = useFieldContext<TValue[]>();
  const id = useId();
  const { isInvalid, errors } = useFieldErrorState(field);

  return (
    <FieldSet>
      <FieldLegend id={`${id}-legend`} variant='label'>
        {label}
      </FieldLegend>
      {description && <FieldDescription>{description}</FieldDescription>}
      <CheckboxGroup
        className='flex flex-wrap gap-x-10'
        {...checkboxGroupProps}
        aria-labelledby={`${id}-legend`}
        value={field.state.value ?? []}
        onValueChange={value => field.handleChange(value as TValue[])}
        onBlur={field.handleBlur}
      >
        {options.map(option => (
          <Field key={option.value} orientation='horizontal' className='w-auto'>
            <Checkbox id={`${id}-${option.value}`} value={option.value} aria-invalid={isInvalid || undefined} />
            <FieldLabel htmlFor={`${id}-${option.value}`} className='font-normal'>
              {option.label}
            </FieldLabel>
          </Field>
        ))}
      </CheckboxGroup>
      {isInvalid && <FieldError errors={errors} />}
    </FieldSet>
  );
}
