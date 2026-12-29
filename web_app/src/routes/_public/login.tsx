import { createFileRoute } from '@tanstack/react-router';

import { PublicLoginForm } from '@/features/auth/public-login-form';

export const Route = createFileRoute('/_public/login')({
  component: RouteComponent,
});

function RouteComponent() {
  const navigate = Route.useNavigate();
  return (
    <div className='flex flex-col justify-center px-4 py-16 sm:py-24'>
      <PublicLoginForm
        navigateToHome={() => navigate({ to: '/' })}
        navigateToOnboarding={() => navigate({ to: '/welcome' })}
        navigateToVerifyOtp={() => navigate({ to: '/verify-otp' })}
      />
    </div>
  );
}
