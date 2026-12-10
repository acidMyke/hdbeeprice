import { createFileRoute, Outlet, redirect } from '@tanstack/react-router';

import { getGetAdminAuthApiAdminAuthMeQueryOptions } from '@/api/generated/client';
import { queryClient } from '@/lib/query';

export const Route = createFileRoute('/admin/_whoareyou')({
  component: Outlet,
  beforeLoad: async () => {
    const { is_authenticated } = await queryClient.query({
      ...getGetAdminAuthApiAdminAuthMeQueryOptions(),
      staleTime: 'static',
    });
    if (is_authenticated) {
      throw redirect({ to: '/admin' });
    }
  },
});
