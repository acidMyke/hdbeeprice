import { toast } from 'sonner';

import { usePostAuthApiAuthRegisterVerifyOtp, useSetGetAuthApiAuthMeQueryData } from '@/api/generated/client';
import { RegisterVerifyOtpPayload } from '@/api/generated/zod';
import { setApiFieldErrors } from '@/components/fields/form-error';
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from '@/components/ui/card';
import { useAppForm } from '@/hooks/form';

export type PublicOtpFormProps = {
  email: string;
  navigateToOnboarding: () => any;
};

export function PublicOtpForm({ email, navigateToOnboarding }: PublicOtpFormProps) {
  const setCheckAuthData = useSetGetAuthApiAuthMeQueryData();
  const verifyOtpMutation = usePostAuthApiAuthRegisterVerifyOtp({
    mutation: {
      onSuccess: async res => {
        toast.success(res.message, { description: `Welcome to HDBee Price, ${res.username}` });
        setCheckAuthData({ is_authenticated: res.is_success, email: res.email, username: res.username });
        await navigateToOnboarding();
      },
    },
  });
  const form = useAppForm({
    defaultValues: { otp: '' },
    validators: { onChange: RegisterVerifyOtpPayload },
    onSubmit: ({ value, formApi }) =>
      verifyOtpMutation.mutate({ data: value }, { onError: error => setApiFieldErrors(formApi, error) }),
  });

  return (
    <Card className='mx-auto w-full max-w-sm'>
      <CardHeader>
        <CardTitle>Verify your email</CardTitle>
        <CardDescription>
          We sent a 6-digit code to <span className='font-medium text-foreground'>{email}</span>
        </CardDescription>
      </CardHeader>
      <CardContent>
        <form className='flex flex-col gap-4' action={() => form.handleSubmit()}>
          <form.AppForm>
            <form.AppField name='otp' children={field => <field.OtpField label='Verification code' autoFocus />} />
            <form.FormError error={verifyOtpMutation.error} />
            <form.SubmitButton className='w-full' pendingLabel='Verifying...'>
              Verify email
            </form.SubmitButton>
            {/* Resend OTP not part of requirements, kill me, i dont wanna do*/}
          </form.AppForm>
        </form>
      </CardContent>
    </Card>
  );
}
