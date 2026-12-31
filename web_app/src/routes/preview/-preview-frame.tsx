import { IconRefresh } from '@tabler/icons-react';
import { CatchBoundary } from '@tanstack/react-router';
import { useCallback, useMemo, useState } from 'react';
import type { ComponentType, ReactNode } from 'react';

import { MOCK_MODES, MockModeContext } from '@/api/mocks/mock-api';
import type { MockMode } from '@/api/mocks/mock-api';
import { Button } from '@/components/ui/button';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';

type PreviewFrameProps = {
  heading: ReactNode;
  Component: ComponentType;
  className?: string;
};

export function PreviewFrame({ heading, Component, className }: PreviewFrameProps) {
  const [resets, setResets] = useState(0);
  const [mockMode, setMockMode] = useState<MockMode>('default');
  const [hasMocks, setHasMocks] = useState(false);

  const onMockApi = useCallback(() => setHasMocks(true), []);
  const mockModeContextValue = useMemo(() => ({ mode: mockMode, onMockApi }), [mockMode, onMockApi]);

  const runKey = `${mockMode}-${resets}`;

  return (
    <div className='space-y-6'>
      <div className='flex flex-wrap items-center justify-between gap-3 border-b pb-4'>
        {heading}
        <div className='flex items-center gap-2'>
          {hasMocks && (
            <Select items={MOCK_MODES} value={mockMode} onValueChange={value => value && setMockMode(value)}>
              <SelectTrigger size='sm' className='w-60' aria-label='API responses'>
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                {MOCK_MODES.map(({ value, label }) => (
                  <SelectItem key={value} value={value}>
                    {label}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          )}
          <Button type='button' size='sm' variant='outline' onClick={() => setResets(count => count + 1)}>
            <IconRefresh data-icon='inline-start' />
            Reset
          </Button>
        </div>
      </div>

      <div className={className}>
        <MockModeContext value={mockModeContextValue}>
          <CatchBoundary key={runKey} getResetKey={() => runKey} errorComponent={PreviewError}>
            <Component />
          </CatchBoundary>
        </MockModeContext>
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
