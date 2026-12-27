import { createFileRoute, Outlet } from '@tanstack/react-router';
import { Toaster } from 'sonner';

import { getGetAuthApiAuthMeQueryOptions, useGetAuthApiAuthMeSuspense } from '@/api/generated/client';
import { PublicFooter } from '@/components/blocks/public-footer';
import { PublicHeader } from '@/components/blocks/public-header';
import { queryClient } from '@/lib/query';

export const Route = createFileRoute('/_public')({
  component: LayoutComponent,
  loader: () => queryClient.query({ ...getGetAuthApiAuthMeQueryOptions(), staleTime: 'static' }),
});

function LayoutComponent() {
  const { data } = useGetAuthApiAuthMeSuspense();

  return (
    <div className='flex min-h-screen flex-col'>
      <PublicHeader isAuthenticated={data.is_authenticated} username={data.username} email={data.email} />
      <div className='flex-1'>
        <Outlet />
      </div>
      <PublicFooter />
      <Toaster />
    </div>
  );
}
