import { Link } from '@tanstack/react-router';
import { toast } from 'sonner';

import { usePostAuthApiAuthRegister, useSetGetAuthApiAuthMeQueryData } from '@/api/generated/client';
import { RegisterPayload } from '@/api/generated/zod/auth';
import { setApiFieldErrors } from '@/components/fields/form-error';
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/card';
import { useAppForm } from '@/hooks/form';

export type PublicRegisterFormProps = {
  navigateToVerifyOtp?: () => any;
};

export function PublicRegisterForm({ navigateToVerifyOtp }: PublicRegisterFormProps) {
  const setCheckAuthData = useSetGetAuthApiAuthMeQueryData();
  const registerMutation = usePostAuthApiAuthRegister({
    mutation: {
      onSuccess: async (_res, { data: { email } }) => {
        toast.success('Verification code sent');
        setCheckAuthData({ is_authenticated: false, ephemeral_purpose: 'registration', email });
        await navigateToVerifyOtp?.();
      },
    },
  });
  const form = useAppForm({
    defaultValues: { name: '', email: '', password: '', confirm_password: '' },
    validators: { onChange: RegisterPayload },
    onSubmit: ({ value, formApi }) =>
      registerMutation.mutate({ data: value }, { onError: error => setApiFieldErrors(formApi, error) }),
  });
  return (
    <Card className='mx-auto w-full max-w-sm'>
      <CardHeader>
        <CardTitle>Create an account</CardTitle>
      </CardHeader>
      <CardContent>
        <form action={() => form.handleSubmit()} className='flex flex-col gap-4'>
          <form.AppForm>
            <form.AppField
              name='name'
              children={field => <field.TextField label='Name' type='name' autoComplete='name' />}
            />
            <form.AppField
              name='email'
              children={field => <field.TextField label='Email' type='email' autoComplete='email' />}
            />
            <form.AppField
              name='password'
              children={field => (
                <field.TextField
                  label='Password'
                  type='password'
                  autoComplete='new-password'
                  description='At least 8 characters, including one letter and one digit.'
                />
              )}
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
            <form.FormError error={registerMutation.error} />
            <form.SubmitButton className='w-full' pendingLabel='Sending code...'>
              Continue
            </form.SubmitButton>
          </form.AppForm>
        </form>

        <p className='mt-4 text-center text-sm text-muted-foreground'>
          Already have an account?{' '}
          <Link to='/login' className='font-medium text-foreground underline underline-offset-4'>
            Sign in
          </Link>
        </p>
      </CardContent>
    </Card>
  );
}
