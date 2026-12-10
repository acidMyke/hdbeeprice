import { createFileRoute } from '@tanstack/react-router';

import { AdminLoginForm } from '@/features/admin_auth/admin-login-form';

export const Route = createFileRoute('/admin/_whoareyou/login')({
  component: RouteComponent,
});

function RouteComponent() {
  const navigate = Route.useNavigate();
  return (
    <div className='flex flex-col justify-center px-4 py-16 sm:py-24'>
      <AdminLoginForm navigateToDash={() => navigate({ to: '/admin' })} />
    </div>
  );
}
