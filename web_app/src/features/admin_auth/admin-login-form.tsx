import { Link } from '@tanstack/react-router';
import { useState } from 'react';

import {
  invalidateGetAdminAuthApiAdminAuthMe,
  usePostAdminAuthApiAdminAuthLogin,
  usePostAdminAuthApiAdminAuthLoginVerifyOtp,
} from '@/api/generated/client';
import { AdminLoginPayload, AdminVerifyOtpPayload } from '@/api/generated/zod';
import { setApiFieldErrors } from '@/components/fields/form-error';
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/card';
import { useAppForm } from '@/hooks/form';
import { queryClient } from '@/lib/query';

type AdminLoginFormProps = {
  navigateToDash: () => any;
};

export function AdminLoginForm({ navigateToDash }: AdminLoginFormProps) {
  const [step, setStep] = useState<0 | 1>(0);

  if (step === 1) return <StepOneForm nextStep={async () => await navigateToDash()} />;

  return <StepZeroForm nextStep={() => setStep(1)} />;
}

type AdminLoginSubFormProps = {
  nextStep: () => any;
  navigateToRegister?: () => any;
};

function StepZeroForm({ nextStep }: AdminLoginSubFormProps) {
  const loginMutation = usePostAdminAuthApiAdminAuthLogin({
    mutation: {
      onSuccess: async () => {
        await nextStep();
      },
    },
  });
  const form = useAppForm({
    defaultValues: { email: '', password: '' },
    validators: { onChange: AdminLoginPayload },
    onSubmit: ({ value, formApi }) =>
      loginMutation.mutate({ data: value }, { onError: error => setApiFieldErrors(formApi, error) }),
  });

  return (
    <Card className='mx-auto w-full max-w-sm'>
      <CardHeader>
        <CardTitle>Welcome back</CardTitle>
      </CardHeader>
      <CardContent>
        <form action={() => form.handleSubmit()} className='flex flex-col gap-4'>
          <form.AppForm>
            <form.AppField
              name='email'
              children={field => <field.TextField label='Email' type='email' autoComplete='email' />}
            />
            <form.AppField
              name='password'
              children={field => <field.TextField label='Password' type='password' autoComplete='current-password' />}
            />
            <form.FormError error={loginMutation.error} />
            <form.SubmitButton className='w-full' pendingLabel='Signing in...'>
              Sign in
            </form.SubmitButton>
          </form.AppForm>
        </form>
        <div className='text-center text-sm text-muted-foreground'>
          Need an admin account?{' '}
          <Link to='/admin/register' className='font-medium text-foreground underline underline-offset-4'>
            Register
          </Link>
        </div>
      </CardContent>
    </Card>
  );
}

function StepOneForm({ nextStep }: AdminLoginSubFormProps) {
  const otpMutation = usePostAdminAuthApiAdminAuthLoginVerifyOtp({
    mutation: {
      onSuccess: async () => {
        await invalidateGetAdminAuthApiAdminAuthMe(queryClient);
        await nextStep();
      },
    },
  });
  const form = useAppForm({
    defaultValues: { otp: '' },
    validators: { onChange: AdminVerifyOtpPayload },
    onSubmit: ({ value, formApi }) =>
      otpMutation.mutate({ data: value }, { onError: error => setApiFieldErrors(formApi, error) }),
  });

  return (
    <Card className='mx-auto w-full max-w-sm'>
      <CardHeader>
        <CardTitle>Two Factor: Email</CardTitle>
      </CardHeader>
      <CardContent>
        <form className='flex flex-col gap-4' action={() => form.handleSubmit()}>
          <form.AppForm>
            <form.AppField name='otp' children={field => <field.OtpField label='Verification code' autoFocus />} />
            <form.FormError error={otpMutation.error} />
            <form.SubmitButton className='w-full' pendingLabel='Verifying...'>
              Verify
            </form.SubmitButton>
          </form.AppForm>
        </form>
      </CardContent>
    </Card>
  );
}
