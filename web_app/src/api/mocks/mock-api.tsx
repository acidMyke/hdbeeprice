import { QueryClient, QueryClientProvider, queryOptions, useQuery } from '@tanstack/react-query';
import { delay, getResponse, http, HttpResponse } from 'msw';
import type { HttpHandler } from 'msw';
import { createContext, useContext, useEffect, useState } from 'react';
import type { ReactNode } from 'react';

import { queryClient } from '@/lib/query';

export const MOCK_MODES = [
  { value: 'default', label: 'Mocks as written' },
  { value: 'slow', label: 'Slow responses' },
  { value: 'load-error', label: 'Server error on load' },
  { value: 'save-error', label: 'Server error on save' },
  { value: 'empty', label: 'Empty lists' },
] as const;
export type MockMode = (typeof MOCK_MODES)[number]['value'];

type MockModeContextValue = {
  mode: MockMode;
  onMockApi: () => void;
};

export const MockModeContext = createContext<MockModeContextValue | null>(null);

const SLOW_MS = 3000;
const serverError = () => new HttpResponse(null, { status: 500 });

const modeHandlers: Record<MockMode, (handlers: readonly HttpHandler[]) => HttpHandler[]> = {
  'default': () => [],
  'slow': () => [http.all('/api/*', () => delay(SLOW_MS))],
  'load-error': () => [http.get('/api/*', serverError)],
  'save-error': () => [http.all('/api/*', ({ request }) => (request.method === 'GET' ? undefined : serverError()))],
  'empty': handlers => [
    http.get('/api/*', async ({ request }) => {
      const response = await getResponse([...handlers], request.clone());
      if (!response?.ok || !response.headers.get('content-type')?.includes('json')) return response;
      const body: unknown = await response.clone().json();
      return Array.isArray(body) ? HttpResponse.json([]) : response;
    }),
  ],
};

async function startNetwork() {
  const { network } = await import('virtual:msw');
  if (network.readyState === 0) {
    network.configure({ handlers: [], onUnhandledFrame: 'bypass', context: { quiet: true } });
    await network.enable();
  }
  return network;
}

const networkQueryOptions = queryOptions({
  queryKey: ['mock-api', 'network'],
  queryFn: startNetwork,
  staleTime: 'static',
  gcTime: Infinity,
  retry: false,
});

const missingMockHandler = http.all('/api/*', ({ request }) => {
  const detail = `No mock for ${request.method} ${new URL(request.url).pathname}`;
  console.error(`[MockApi] ${detail}`);
  return HttpResponse.json({ detail }, { status: 501 });
});

function createPreviewClient() {
  const defaultOptions = queryClient.getDefaultOptions();
  return new QueryClient({
    defaultOptions: { ...defaultOptions, queries: { ...defaultOptions.queries, retry: false } },
  });
}

export type MockApiProps = {
  handlers: readonly HttpHandler[];
  children: ReactNode;
};

export function MockApi({ handlers, children }: MockApiProps) {
  const { data: network, error } = useQuery(networkQueryOptions);
  const { mode = 'default', onMockApi } = useContext(MockModeContext) ?? {};
  const [session, setSession] = useState<{ id: string; client: QueryClient }>();

  useEffect(() => onMockApi?.(), [onMockApi]);

  useEffect(() => {
    if (!network) return;
    network.use(...modeHandlers[mode](handlers), ...handlers, missingMockHandler);
    setSession({ id: crypto.randomUUID(), client: createPreviewClient() });
    return () => network.resetHandlers();
  }, [network, handlers, mode]);

  if (error) {
    return (
      <p role='alert' className='text-sm text-destructive'>
        Could not start the API mocks: {error.message}
      </p>
    );
  }

  if (!session) {
    return null;
  }

  return (
    <QueryClientProvider key={session.id} client={session.client}>
      {children}
    </QueryClientProvider>
  );
}
