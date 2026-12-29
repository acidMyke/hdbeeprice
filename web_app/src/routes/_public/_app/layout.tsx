import { createFileRoute, Outlet, redirect } from '@tanstack/react-router';

import { getGetAuthApiAuthMeQueryOptions } from '@/api/generated/client';
import { queryClient } from '@/lib/query';

export const Route = createFileRoute('/_public/_app')({
  component: LayoutComponent,
  beforeLoad: async () => {
    const { is_authenticated } = await queryClient.query({ ...getGetAuthApiAuthMeQueryOptions(), staleTime: 'static' });
    if (!is_authenticated) {
      throw redirect({ to: '/login' });
    }
  },
});

function LayoutComponent() {
  return <Outlet />;
}
