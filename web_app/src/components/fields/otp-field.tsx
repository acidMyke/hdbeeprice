import type { ComponentProps, ReactNode } from 'react';

import { Field, FieldDescription, FieldError, FieldLabel } from '@/components/ui/field';
import { InputOTP, InputOTPGroup, InputOTPSlot } from '@/components/ui/input-otp';
import { useFieldContext } from '@/hooks/form-context';

import { useFieldErrorState } from './field-errors';

export type OtpFieldProps = Omit<
  ComponentProps<'input'>,
  'ref' | 'value' | 'onChange' | 'onBlur' | 'maxLength' | 'children'
> & {
  label: ReactNode;
  description?: ReactNode;
  containerClassName?: string;
};

export function OtpField({ label, description, containerClassName = 'justify-center', ...otpProps }: OtpFieldProps) {
  const field = useFieldContext<string>();
  const { isInvalid, errors } = useFieldErrorState(field);

  return (
    <Field data-invalid={isInvalid || undefined}>
      <FieldLabel>{label}</FieldLabel>
      <InputOTP
        {...otpProps}
        minLength={6}
        maxLength={6}
        containerClassName={containerClassName}
        value={field.state.value ?? ''}
        onChange={value => field.handleChange(value)}
        onBlur={field.handleBlur}
        aria-label={typeof label === 'string' ? label : undefined}
        aria-invalid={isInvalid || undefined}
      >
        <InputOTPGroup>
          <InputOTPSlot index={0} />
          <InputOTPSlot index={1} />
          <InputOTPSlot index={2} />
          <InputOTPSlot index={3} />
          <InputOTPSlot index={4} />
          <InputOTPSlot index={5} />
        </InputOTPGroup>
      </InputOTP>
      {description && <FieldDescription>{description}</FieldDescription>}
      {isInvalid && <FieldError errors={errors} />}
    </Field>
  );
}
