import { createFileRoute, redirect } from '@tanstack/react-router';

import { getGetAuthApiAuthMeQueryOptions, useGetAuthApiAuthMeSuspense } from '@/api/generated/client';
import { PublicOtpForm } from '@/features/auth/public-otp-form';
import { queryClient } from '@/lib/query';

export const Route = createFileRoute('/_public/verify-otp')({
  component: RouteComponent,
  loader: async () => {
    const { ephemeral_purpose } = await queryClient.query({
      ...getGetAuthApiAuthMeQueryOptions(),
      staleTime: 'static',
    });
    if (ephemeral_purpose !== 'registration') {
      throw redirect({ to: '/' });
    }
  },
});

function RouteComponent() {
  const navigate = Route.useNavigate();
  const authMeQuery = useGetAuthApiAuthMeSuspense();

  return (
    <div className='flex flex-col justify-center px-4 py-16 sm:py-24'>
      <PublicOtpForm email={authMeQuery.data.email!} navigateToOnboarding={() => navigate({ to: '/welcome' })} />
    </div>
  );
}
