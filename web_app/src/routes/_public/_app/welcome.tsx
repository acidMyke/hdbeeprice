import { createFileRoute, Link, redirect } from '@tanstack/react-router';

import { getGetAuthApiAuthMeQueryOptions, useGetAuthApiAuthMeSuspense } from '@/api/generated/client';
import { Button } from '@/components/ui/button';
import { prefetchProfileOptions } from '@/features/profile/prefetch';
import { ProfileForm } from '@/features/profile/profile-form';
import { markProfileSkipped } from '@/features/profile/skip';
import { queryClient } from '@/lib/query';

export const Route = createFileRoute('/_public/_app/welcome')({
  component: RouteComponent,
  loader: async () => {
    const { profile_completed } = await queryClient.query({
      ...getGetAuthApiAuthMeQueryOptions(),
      staleTime: 'static',
    });
    if (profile_completed) {
      throw redirect({ to: '/' });
    }
    await prefetchProfileOptions();
  },
});

function RouteComponent() {
  const navigate = Route.useNavigate();
  const { data: me } = useGetAuthApiAuthMeSuspense();

  return (
    <div className='mx-auto flex w-full max-w-4xl flex-col gap-6 px-4 py-10 sm:px-6'>
      <div className='flex flex-col gap-2'>
        <h1 className='font-heading text-2xl font-semibold'>Tell us a bit about you</h1>
        <p className='text-sm text-muted-foreground'>
          This helps us show the towns and information that matter to you. It takes 1 minute.
        </p>
      </div>
      <ProfileForm
        submitLabel='Save and continue'
        secondaryAction={
          <Button
            size='lg'
            variant='outline'
            className='sm:min-w-32'
            render={<Link to='/predict' onClick={() => me.email && markProfileSkipped(me.email)} />}
            nativeButton={false}
          >
            Skip for now
          </Button>
        }
        onSaved={() => navigate({ to: '/predict' })}
      />
    </div>
  );
}
