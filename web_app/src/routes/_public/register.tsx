import { createFileRoute } from '@tanstack/react-router';

import { PublicRegisterForm } from '@/features/auth/public-register-form';

export const Route = createFileRoute('/_public/register')({
  component: RouteComponent,
});

function RouteComponent() {
  const navigate = Route.useNavigate();
  return (
    <div className='flex flex-col justify-center px-4 py-16 sm:py-24'>
      <PublicRegisterForm navigateToVerifyOtp={() => navigate({ to: '/verify-otp' })} />
    </div>
  );
}
