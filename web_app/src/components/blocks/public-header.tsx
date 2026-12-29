import { IconChevronDown, IconLogout } from '@tabler/icons-react';
import { Link, useRouter } from '@tanstack/react-router';

import { invalidateGetAuthApiAuthMe, usePostAuthApiAuthLogout } from '@/api/generated/client';
import { Logo } from '@/components/blocks/logo';
import { Button } from '@/components/ui/button';
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuGroup,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu';
import { APP_ACCOUNT_NAVIGATIONS, NAVIGATIONS, PUBLIC_AUTH_NAVIGATIONS } from '@/lib/constants';
import { queryClient } from '@/lib/query';

type PublicHeaderProps = {
  isAuthenticated: boolean;
  username?: string | null;
  email?: string | null;
};

type NavLinkProp = {
  to: string;
  label: string;
};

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

export function PublicHeader({ isAuthenticated, username, email }: PublicHeaderProps) {
  const router = useRouter();
  const logout = usePostAuthApiAuthLogout();

  const handleLogout = () => {
    logout.mutate(undefined, {
      onSuccess: async () => {
        await invalidateGetAuthApiAuthMe(queryClient);
        await router.invalidate();
        await router.navigate({ to: '/' });
      },
    });
  };

  return (
    <header className='sticky top-0 z-40 w-full border-b bg-background/80 backdrop-blur-sm'>
      <div className='mx-auto flex h-16 w-full max-w-6xl items-center justify-between gap-4 px-4 sm:px-6'>
        <Link to='/' className='shrink-0' aria-label='HDBeePrice home'>
          <Logo />
        </Link>

        <nav className='flex items-center gap-6' aria-label='Main navigation'>
          {NAVIGATIONS.map(
            ({ label, showHeader, requireAuth, to }) =>
              showHeader && (!requireAuth || isAuthenticated) && <NavLink key={to} to={to} label={label} />,
          )}
          {isAuthenticated ? (
            <DropdownMenu>
              <DropdownMenuTrigger render={<Button variant='ghost' size='sm' aria-label='Account menu' />}>
                <span className='max-w-40 truncate'>{username ?? email ?? 'Account'}</span>
                <IconChevronDown data-icon='inline-end' />
              </DropdownMenuTrigger>
              <DropdownMenuContent align='end' className='w-56'>
                <DropdownMenuGroup>
                  {email && <DropdownMenuLabel className='truncate'>{email}</DropdownMenuLabel>}
                  {APP_ACCOUNT_NAVIGATIONS.map(({ label, to }) => (
                    <DropdownMenuItem key={to} render={<Link to={to} />}>
                      {label}
                    </DropdownMenuItem>
                  ))}
                </DropdownMenuGroup>
                <DropdownMenuSeparator />
                <DropdownMenuItem onClick={handleLogout} disabled={logout.isPending}>
                  <IconLogout />
                  Logout
                </DropdownMenuItem>
              </DropdownMenuContent>
            </DropdownMenu>
          ) : (
            PUBLIC_AUTH_NAVIGATIONS.map(({ label, to }) => <NavLink key={to} to={to} label={label} />)
          )}
        </nav>
      </div>
    </header>
  );
}
