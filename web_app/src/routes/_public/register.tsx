import { createFileRoute } from '@tanstack/react-router';

import { PublicRegisterForm } from '@/features/auth/register';

export const Route = createFileRoute('/_public/register')({
  component: RouteComponent,
});

function RouteComponent() {
  return (
    <div className='flex flex-col justify-center px-4 py-16 sm:py-24'>
      <PublicRegisterForm />
    </div>
  );
}
