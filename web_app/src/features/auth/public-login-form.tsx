import { Link } from '@tanstack/react-router';
import { toast } from 'sonner';

import {
  invalidateGetAuthApiAuthMe,
  usePostAuthApiAuthLogin,
  useSetGetAuthApiAuthMeQueryData,
} from '@/api/generated/client';
import { LoginPayload } from '@/api/generated/zod/auth';
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/card';
import { useAppForm } from '@/hooks/form';
import { queryClient } from '@/lib/query';

export type PublicLoginFormProps = {
  navigateToVerifyOtp?: () => any;
  navigateToHome?: () => any;
};

export function PublicLoginForm({ navigateToHome, navigateToVerifyOtp }: PublicLoginFormProps) {
  const setCheckAuthData = useSetGetAuthApiAuthMeQueryData();
  const loginMutation = usePostAuthApiAuthLogin({
    mutation: {
      onSuccess: async (res, { data: { email } }) => {
        if (res.requires_verify_otp) {
          toast.success('Account not verified, verification code sent');
          setCheckAuthData({ is_authenticated: false, ephemeral_purpose: 'registration', email });
          await navigateToVerifyOtp?.();
        } else {
          toast.success('Welcome back!');
          await invalidateGetAuthApiAuthMe(queryClient);
          await navigateToHome?.();
        }
      },
      onError: async error => {
        console.error(error);
        // TODO: Handle error
      },
    },
  });
  const form = useAppForm({
    defaultValues: { email: '', password: '' },
    validators: { onChange: LoginPayload },
    onSubmit: ({ value }) => loginMutation.mutate({ data: value }),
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
            <form.SubmitButton className='w-full' pendingLabel='Signing in...'>
              Sign in
            </form.SubmitButton>
          </form.AppForm>
        </form>
        <div className='text-center text-sm text-muted-foreground'>
          Don't have an account?{' '}
          <Link to='/register' className='font-medium text-foreground underline underline-offset-4'>
            Create one
          </Link>
        </div>
      </CardContent>
    </Card>
  );
}
