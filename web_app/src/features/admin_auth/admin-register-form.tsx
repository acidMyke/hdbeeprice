import { Link } from '@tanstack/react-router';
import { useState } from 'react';

import {
  invalidateGetAdminAuthApiAdminAuthMe,
  usePostAdminAuthApiAdminAuthRegister,
  usePostAdminAuthApiAdminAuthRegisterComplete,
  usePostAdminAuthApiAdminAuthRegisterVerifyOtp,
} from '@/api/generated/client';
import { AdminCompleteRegistrationPayload, AdminRegisterPayload, AdminVerifyOtpPayload } from '@/api/generated/zod';
import { setApiFieldErrors } from '@/components/fields/form-error';
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/card';
import { useAppForm } from '@/hooks/form';
import { queryClient } from '@/lib/query';

type AdminRegisterFormProps = {
  navigateToDash: () => any;
  navigateToLogin: () => any;
};

export function AdminRegisterForm({ navigateToDash }: AdminRegisterFormProps) {
  const [step, setStep] = useState<0 | 1 | 2>(0);

  if (step === 2) return <StepTwoForm nextStep={async () => await navigateToDash()} />;
  if (step === 1) return <StepOneForm nextStep={() => setStep(2)} />;
  return <StepZeroForm nextStep={() => setStep(1)} />;
}

type AdminRegisterCommonProps = {
  nextStep: () => any;
};

function StepZeroForm({ nextStep }: AdminRegisterCommonProps) {
  const registerMutation = usePostAdminAuthApiAdminAuthRegister({
    mutation: {
      onSuccess: () => {
        nextStep();
      },
    },
  });
  const form = useAppForm({
    defaultValues: { email: '', name: '' },
    validators: { onChange: AdminRegisterPayload },
    onSubmit: ({ value, formApi }) =>
      registerMutation.mutate({ data: value }, { onError: error => setApiFieldErrors(formApi, error) }),
  });
  return (
    <Card className='mx-auto w-full max-w-sm'>
      <CardHeader>
        <CardTitle>Register an account</CardTitle>
      </CardHeader>
      <CardContent>
        <form action={() => form.handleSubmit()} className='flex flex-col gap-4'>
          <form.AppForm>
            <form.AppField
              name='name'
              children={field => <field.TextField label='Name' placeholder='Alice Bob' autoComplete='name' />}
            />
            <form.AppField
              name='email'
              children={field => (
                <field.TextField label='Email' type='email' placeholder='ab123@uowmail.edu.au' autoComplete='email' />
              )}
            />
            <form.FormError error={registerMutation.error} />
            <form.SubmitButton className='w-full' pendingLabel='Sending code...'>
              Send Code
            </form.SubmitButton>
          </form.AppForm>
        </form>
        <div className='text-center text-sm text-muted-foreground'>
          Already have an admin account?{' '}
          <Link to='/admin/login' className='font-medium text-foreground underline underline-offset-4'>
            Sign in
          </Link>
        </div>
      </CardContent>
    </Card>
  );
}

function StepOneForm({ nextStep }: AdminRegisterCommonProps) {
  const verifyOtpMutation = usePostAdminAuthApiAdminAuthRegisterVerifyOtp({
    mutation: {
      onSuccess: () => {
        nextStep();
      },
    },
  });
  const form = useAppForm({
    defaultValues: { otp: '' },
    validators: { onChange: AdminVerifyOtpPayload },
    onSubmit: ({ value, formApi }) =>
      verifyOtpMutation.mutate({ data: value }, { onError: error => setApiFieldErrors(formApi, error) }),
  });
  return (
    <Card className='mx-auto w-full max-w-sm'>
      <CardHeader>
        <CardTitle>Verify your email</CardTitle>
      </CardHeader>
      <CardContent>
        <form action={() => form.handleSubmit()} className='flex flex-col gap-4'>
          <form.AppForm>
            <form.AppField name='otp' children={field => <field.OtpField label='Verification code' autoFocus />} />
            <form.FormError error={verifyOtpMutation.error} />
            <form.SubmitButton className='w-full' pendingLabel='Verifying...'>
              Verify
            </form.SubmitButton>
          </form.AppForm>
        </form>
      </CardContent>
    </Card>
  );
}

function StepTwoForm({ nextStep }: AdminRegisterCommonProps) {
  const completeMutation = usePostAdminAuthApiAdminAuthRegisterComplete({
    mutation: {
      onSuccess: async () => {
        await invalidateGetAdminAuthApiAdminAuthMe(queryClient);
        await nextStep();
      },
    },
  });
  const form = useAppForm({
    defaultValues: { password: '', confirm_password: '' },
    validators: { onChange: AdminCompleteRegistrationPayload },
    onSubmit: ({ value, formApi }) =>
      completeMutation.mutate({ data: value }, { onError: error => setApiFieldErrors(formApi, error) }),
  });
  return (
    <Card className='mx-auto w-full max-w-sm'>
      <CardHeader>
        <CardTitle>Choose a password</CardTitle>
      </CardHeader>
      <CardContent>
        <form action={() => form.handleSubmit()} className='flex flex-col gap-4'>
          <form.AppForm>
            <form.AppField
              name='password'
              children={field => <field.TextField label='Password' type='password' autoComplete='new-password' />}
            />
            <form.AppField
              name='confirm_password'
              validators={{
                onChangeListenTo: ['password'],
                onChange: ({ value, fieldApi }) => {
                  if (!value) return 'Confirm your password';
                  const password = fieldApi.form.getFieldValue('password');
                  return value === password ? undefined : 'Passwords do not match';
                },
              }}
              children={field => (
                <field.TextField label='Confirm password' type='password' autoComplete='new-password' />
              )}
            />
            <form.FormError error={completeMutation.error} />
            <form.SubmitButton className='w-full' pendingLabel='Creating...'>
              Create account
            </form.SubmitButton>
          </form.AppForm>
        </form>
      </CardContent>
    </Card>
  );
}
