import { IconRefresh } from '@tabler/icons-react';
import { CatchBoundary } from '@tanstack/react-router';
import { useState } from 'react';
import type { ComponentType, ReactNode } from 'react';

import { Button } from '@/components/ui/button';

type PreviewFrameProps = {
  heading: ReactNode;
  Component: ComponentType;
  className?: string;
};

export function PreviewFrame({ heading, Component, className }: PreviewFrameProps) {
  const [resets, setResets] = useState(0);

  const runKey = `${resets}`;

  return (
    <div className='space-y-6'>
      <div className='flex flex-wrap items-center justify-between gap-3 border-b pb-4'>
        {heading}
        <div className='flex items-center gap-2'>
          <Button type='button' size='sm' variant='outline' onClick={() => setResets(count => count + 1)}>
            <IconRefresh data-icon='inline-start' />
            Reset
          </Button>
        </div>
      </div>

      <div className={className}>
        <CatchBoundary key={runKey} getResetKey={() => runKey} errorComponent={PreviewError}>
          <Component />
        </CatchBoundary>
      </div>
    </div>
  );
}

function PreviewError({ error }: { error: unknown }) {
  return (
    <div role='alert' className='space-y-2 text-sm text-destructive'>
      <p className='font-medium'>This preview crashed. The console has the full error.</p>
      <pre className='overflow-x-auto whitespace-pre-wrap'>
        {error instanceof Error ? error.message : String(error)}
      </pre>
    </div>
  );
}
