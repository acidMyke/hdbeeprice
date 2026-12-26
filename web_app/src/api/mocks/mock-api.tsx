import { queryOptions, useQuery } from '@tanstack/react-query';
import { http, HttpResponse } from 'msw';
import type { HttpHandler } from 'msw';
import { useEffect } from 'react';
import type { ReactNode } from 'react';

export async function startNetwork(handlers: HttpHandler[] = []) {
  const { network } = await import('virtual:msw');
  if (network.readyState === 0) {
    network.configure({ handlers, onUnhandledFrame: 'bypass' });
    await network.enable();
  }
  return network;
}

const networkQueryOptions = queryOptions({
  queryKey: ['mock-api', 'network'],
  queryFn: () => startNetwork(),
  staleTime: 'static',
  gcTime: Infinity,
  retry: false,
});

const missingMockHandler = http.all('/api/*', ({ request }) => {
  const detail = `No mock for ${request.method} ${new URL(request.url).pathname}`;
  console.error(`[MockApi] ${detail}`);
  return HttpResponse.json({ detail }, { status: 501 });
});

export type MockApiProps = {
  handlers: readonly HttpHandler[];
  children: ReactNode;
};

export function MockApi({ handlers, children }: MockApiProps) {
  const { data: network, error } = useQuery(networkQueryOptions);

  useEffect(() => {
    if (!network) return;
    network.use(...handlers, missingMockHandler);
    return () => network.resetHandlers();
  }, [network, handlers]);

  if (error) {
    return (
      <p role='alert' className='text-sm text-destructive'>
        Could not start the API mocks: {error.message}
      </p>
    );
  }

  return children;
}
