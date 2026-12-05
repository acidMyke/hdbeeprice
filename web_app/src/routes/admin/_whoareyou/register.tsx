import { createFileRoute } from '@tanstack/react-router';

import { AdminRegisterForm } from '@/features/admin_auth/admin-register-form';

export const Route = createFileRoute('/admin/_whoareyou/register')({
  component: RouteComponent,
});

function RouteComponent() {
  const navigate = Route.useNavigate();
  return (
    <div className='flex flex-col justify-center px-4 py-16 sm:py-24'>
      <AdminRegisterForm navigateToDash={() => navigate({ to: '/admin' })} />
    </div>
  );
}
