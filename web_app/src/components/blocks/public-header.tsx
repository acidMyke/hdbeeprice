import { Link } from '@tanstack/react-router';
import { Suspense } from 'react';

import { useGetAuthApiAuthMeSuspense } from '@/api/generated/client';
import { Logo } from '@/components/blocks/logo';
import { Skeleton } from '@/components/ui/skeleton';
import { PUBLIC_AUTH_NAVIGATIONS, PUBLIC_NAVIGATIONS } from '@/lib/constants';

type NavLinkProp = Omit<
  (typeof PUBLIC_NAVIGATIONS | typeof PUBLIC_AUTH_NAVIGATIONS)[number],
  'showHeader' | 'showFooter'
>;

function NavLink({ to, label }: NavLinkProp) {
  return (
    <Link
      to={to}
      className='text-sm font-medium text-muted-foreground transition-colors hover:text-foreground'
      activeProps={{ className: 'text-foreground' }}
    >
      {label}
    </Link>
  );
}

export function PublicHeader() {
  return (
    <header className='sticky top-0 z-40 w-full border-b bg-background/80 backdrop-blur-sm'>
      <div className='mx-auto flex h-16 w-full max-w-6xl items-center justify-between gap-4 px-4 sm:px-6'>
        <Link to='/' className='shrink-0' aria-label='HDBeePrice home'>
          <Logo />
        </Link>

        <nav className='flex items-center gap-6' aria-label='Main navigation'>
          {PUBLIC_NAVIGATIONS.map(
            ({ label, showHeader, to }) => showHeader && <NavLink key={to} to={to} label={label} />,
          )}
          <Suspense fallback={<AuthNavSkeleton />}>
            <AuthNav />
          </Suspense>
        </nav>
      </div>
    </header>
  );
}

function AuthNavSkeleton() {
  return (
    <div className='flex h-9 items-center gap-3'>
      <Skeleton className='h-4 w-10' />
      <Skeleton className='h-9 w-22 rounded-md' />
    </div>
  );
}

function AuthNav() {
  const { data } = useGetAuthApiAuthMeSuspense();
  const { is_authenticated, email, username } = data;
  if (!is_authenticated) {
    return (
      <>
        {PUBLIC_AUTH_NAVIGATIONS.map(({ label, to }) => (
          <NavLink key={to} to={to} label={label} />
        ))}
      </>
    );
  }

  return (
    <div className='flex items-center gap-4'>
      <div className='flex flex-col items-end leading-tight'>
        <span className='text-sm font-medium'>{username}</span>
        <span className='text-xs text-muted-foreground'>{email}</span>
      </div>
    </div>
  );
}
