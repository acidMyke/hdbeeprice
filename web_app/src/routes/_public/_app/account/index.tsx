import { createFileRoute } from '@tanstack/react-router';

import { getGetAuthApiAuthMeQueryOptions, getGetUserApiUserProfileQueryOptions } from '@/api/generated/client';
import { prefetchProfileOptions } from '@/features/profile/prefetch';
import { ProfileForm } from '@/features/profile/profile-form';
import { queryClient } from '@/lib/query';

export const Route = createFileRoute('/_public/_app/account/')({
  component: RouteComponent,
  loader: async () => {
    const { profile_completed } = await queryClient.query({
      ...getGetAuthApiAuthMeQueryOptions(),
      staleTime: 'static',
    });
    const [profile] = await Promise.all([
      profile_completed
        ? queryClient.query({ ...getGetUserApiUserProfileQueryOptions(), staleTime: 'static' })
        : undefined,
      prefetchProfileOptions(),
    ]);
    return { profile };
  },
});

function RouteComponent() {
  const { profile } = Route.useLoaderData();

  return (
    <div className='mx-auto flex w-full max-w-4xl flex-col gap-6 px-4 py-10 sm:px-6'>
      <div className='flex flex-col gap-2'>
        <h1 className='font-heading text-2xl font-semibold'>Account settings</h1>
        <p className='text-sm text-muted-foreground'>
          We use these answers to show the towns and information that matter to you.
        </p>
      </div>
      <ProfileForm profile={profile} submitLabel='Save changes' />
    </div>
  );
}
