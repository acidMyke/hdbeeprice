import { noop } from '@tanstack/react-query';
import { createFileRoute, redirect } from '@tanstack/react-router';

import {
  getGetAuthApiAuthMeQueryOptions,
  getGetUserApiUserProfileQueryOptions,
  invalidateGetAuthApiAuthMe,
  usePostUserApiUserProfileSkip,
} from '@/api/generated/client';
import { Button } from '@/components/ui/button';
import { prefetchProfileOptions } from '@/features/profile/prefetch';
import { ProfileForm } from '@/features/profile/profile-form';
import { queryClient } from '@/lib/query';

export const Route = createFileRoute('/_public/_app/welcome')({
  component: RouteComponent,
  loader: async () => {
    const { profile_completed, profile_skipped } = await queryClient.query({
      ...getGetAuthApiAuthMeQueryOptions(),
      staleTime: 'static',
    });
    if (profile_completed || profile_skipped) {
      throw redirect({ to: '/' });
    }
    const [profile] = await Promise.all([
      queryClient.query(getGetUserApiUserProfileQueryOptions()).catch(noop),
      prefetchProfileOptions(),
    ]);
    return { profile: profile ?? undefined };
  },
});

function RouteComponent() {
  const navigate = Route.useNavigate();
  const { profile } = Route.useLoaderData();
  const skipMutation = usePostUserApiUserProfileSkip({
    mutation: {
      onSuccess: () => invalidateGetAuthApiAuthMe(queryClient),
      onError: error => console.error(error),
      onSettled: () => navigate({ to: '/predict' }),
    },
  });

  return (
    <div className='mx-auto flex w-full max-w-4xl flex-col gap-6 px-4 py-10 sm:px-6'>
      <div className='flex flex-col gap-2'>
        <h1 className='font-heading text-2xl font-semibold'>Tell us a bit about you</h1>
        <p className='text-sm text-muted-foreground'>
          This helps us show the towns and information that matter to you. It takes 1 minute.
        </p>
      </div>
      <ProfileForm
        profile={profile}
        submitLabel='Save and continue'
        secondaryAction={
          <Button
            size='lg'
            variant='outline'
            className='sm:min-w-32'
            disabled={skipMutation.isPending}
            onClick={() => skipMutation.mutate()}
          >
            Skip for now
          </Button>
        }
        onSaved={() => navigate({ to: '/predict' })}
      />
    </div>
  );
}
