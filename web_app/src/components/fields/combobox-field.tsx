import { useId, useState } from 'react';
import type { ComponentProps, ReactNode } from 'react';

import {
  Combobox,
  ComboboxContent,
  ComboboxEmpty,
  ComboboxInput,
  ComboboxItem,
  ComboboxList,
} from '@/components/ui/combobox';
import { Field, FieldDescription, FieldError, FieldLabel } from '@/components/ui/field';
import { useFieldContext } from '@/hooks/form-context';

import { useFieldErrorState } from './field-errors';
import type { SelectOption } from './select-field';

export type ComboboxFieldProps = Omit<
  ComponentProps<typeof ComboboxInput>,
  'id' | 'value' | 'defaultValue' | 'onChange' | 'onBlur' | 'children' | 'showTrigger' | 'showClear'
> & {
  label: ReactNode;
  description?: ReactNode;
  options: readonly SelectOption[];
  isLoading?: boolean;
  emptyMessage?: ReactNode;
  listHint?: ReactNode;
  formatInput?: (text: string) => string;
  onInputChange?: (text: string) => void;
};

export function ComboboxField({
  label,
  description,
  options,
  isLoading = false,
  emptyMessage,
  listHint,
  formatInput,
  onInputChange,
  ...inputProps
}: ComboboxFieldProps) {
  const field = useFieldContext<string>();
  const id = useId();
  const [isOpen, setIsOpen] = useState(false);
  const { isInvalid, errors } = useFieldErrorState(field);
  const hasList = options.length > 0 || isLoading || Boolean(emptyMessage);

  const changeText = (text: string) => {
    const nextText = formatInput ? formatInput(text) : text;
    field.handleChange(nextText);
    onInputChange?.(nextText);
  };

  return (
    <Field data-invalid={isInvalid || undefined}>
      <FieldLabel htmlFor={id}>{label}</FieldLabel>
      <Combobox
        items={options}
        filter={null}
        itemToStringLabel={option => option.value}
        open={isOpen && hasList}
        onOpenChange={setIsOpen}
        value={options.find(option => option.value === field.state.value) ?? null}
        onValueChange={option => option && changeText(option.value)}
        inputValue={field.state.value}
        onInputValueChange={(text, { reason }) => {
          if (reason === 'input-change') changeText(text);
        }}
      >
        <ComboboxInput
          autoComplete='off'
          {...inputProps}
          id={id}
          showTrigger={hasList}
          onBlur={field.handleBlur}
          aria-invalid={isInvalid || undefined}
        />
        <ComboboxContent>
          <ComboboxEmpty>{isLoading ? 'Searching...' : emptyMessage}</ComboboxEmpty>
          <ComboboxList>
            {(option: SelectOption) => (
              <ComboboxItem key={option.value} value={option}>
                {option.label}
              </ComboboxItem>
            )}
          </ComboboxList>
          {options.length > 0 && listHint && (
            <p className='border-t px-2 py-1.5 text-center text-sm text-muted-foreground'>{listHint}</p>
          )}
        </ComboboxContent>
      </Combobox>
      {description && <FieldDescription>{description}</FieldDescription>}
      {isInvalid && <FieldError errors={errors} />}
    </Field>
  );
}
