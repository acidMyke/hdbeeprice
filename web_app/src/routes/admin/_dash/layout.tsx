import { createFileRoute, Outlet, redirect } from '@tanstack/react-router';

import { getGetAdminAuthApiAdminAuthMeQueryOptions } from '@/api/generated/client';
import { AdminSidemenu } from '@/components/blocks/admin-sidemenu';
import { queryClient } from '@/lib/query';

export const Route = createFileRoute('/admin/_dash')({
  component: LayoutComponent,
  beforeLoad: async () => {
    const { is_authenticated } = await queryClient.query({
      ...getGetAdminAuthApiAdminAuthMeQueryOptions(),
      staleTime: 'static',
    });
    if (!is_authenticated) {
      throw redirect({ to: '/admin/login' });
    }
  },
});

function LayoutComponent() {
  return (
    <div className='flex flex-1'>
      <AdminSidemenu />
      <main className='min-w-0 flex-1 p-6 sm:p-8'>
        <Outlet />
      </main>
    </div>
  );
}
