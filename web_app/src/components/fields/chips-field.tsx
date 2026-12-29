import { IconPlus, IconX } from '@tabler/icons-react';
import type { ReactNode } from 'react';

import { Button } from '@/components/ui/button';
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu';
import { FieldDescription, FieldError, FieldLegend, FieldSet } from '@/components/ui/field';
import { useFieldContext } from '@/hooks/form-context';

import { useFieldErrorState } from './field-errors';

export type ChipsFieldProps<TValue extends string> = {
  label: ReactNode;
  description?: ReactNode;
  addLabel: string;
  options: ReadonlyArray<{ label: string; value: TValue }>;
  /** Most options that can be picked */
  max?: number;
};

/** Picks several options, shown as removable chips in the order they were picked. */
export function ChipsField<TValue extends string>({
  label,
  description,
  addLabel,
  options,
  max = Infinity,
}: ChipsFieldProps<TValue>) {
  const field = useFieldContext<TValue[]>();
  const { isInvalid, errors } = useFieldErrorState(field);
  const selected = field.state.value ?? [];

  return (
    <FieldSet className='gap-3'>
      <FieldLegend variant='label'>{label}</FieldLegend>
      {description && <FieldDescription>{description}</FieldDescription>}
      <div className='flex flex-wrap gap-2'>
        {selected.map(value => {
          const optionLabel = options.find(option => option.value === value)?.label ?? value;
          return (
            <Button
              key={value}
              type='button'
              variant='secondary'
              className='rounded-full px-4'
              aria-label={`Remove ${optionLabel}`}
              onClick={() => field.handleChange(selected.filter(other => other !== value))}
            >
              {optionLabel}
              <IconX data-icon='inline-end' />
            </Button>
          );
        })}
        <DropdownMenu onOpenChange={open => !open && field.handleBlur()}>
          <DropdownMenuTrigger
            disabled={selected.length >= max}
            render={
              <Button
                type='button'
                variant='outline'
                className='rounded-full px-4'
                aria-invalid={isInvalid || undefined}
              />
            }
          >
            <IconPlus data-icon='inline-start' />
            {addLabel}
          </DropdownMenuTrigger>
          {/* The list scrolls inside the popup: the popup's blurred background does not scroll along */}
          <DropdownMenuContent className='w-52 overflow-hidden p-0'>
            <div className='max-h-[min(18rem,var(--available-height))] overflow-y-auto p-1'>
              {options
                .filter(option => !selected.includes(option.value))
                .map(option => (
                  <DropdownMenuItem key={option.value} onClick={() => field.handleChange([...selected, option.value])}>
                    {option.label}
                  </DropdownMenuItem>
                ))}
            </div>
          </DropdownMenuContent>
        </DropdownMenu>
      </div>
      {isInvalid && <FieldError errors={errors} />}
    </FieldSet>
  );
}
