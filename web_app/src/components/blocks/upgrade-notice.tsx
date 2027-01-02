import { IconLock } from '@tabler/icons-react';
import { Link } from '@tanstack/react-router';
import type { ReactNode } from 'react';

import { Button } from '@/components/ui/button';

export function UpgradeNotice({ title, children }: { title: ReactNode; children?: ReactNode }) {
  return (
    <div
      role='status'
      className='flex flex-wrap items-center gap-x-4 gap-y-3 rounded-xl border border-primary/30 bg-primary/5 p-4 text-sm'
    >
      <IconLock className='size-5 shrink-0 text-primary' />
      <div className='flex flex-1 flex-col gap-0.5'>
        <p className='font-medium'>{title}</p>
        {children && <p className='text-muted-foreground'>{children}</p>}
      </div>
      <Button render={<Link to='/plans' />} nativeButton={false}>
        Upgrade
      </Button>
    </div>
  );
}
