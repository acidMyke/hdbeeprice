import { RouterProvider } from '@tanstack/react-router';
import ReactDOM from 'react-dom/client';

import { queryClient } from './lib/query';
import { getRouter } from './router';

const router = getRouter();

const rootElement = document.getElementById('app')!;

if (import.meta.env.VITE_API_MOCKING === 'true') {
  const [{ network }, { default: handlers }] = await Promise.all([
    import('virtual:msw'),
    import('@/api/mocks/handlers'),
  ]);
  network.configure({
    handlers,
    onUnhandledFrame: 'bypass',
  });
  await network.enable();

  if (import.meta.hot) {
    import.meta.hot.accept('@/api/mocks/handlers', async newModule => {
      if (newModule) {
        network.configure({ handlers: newModule.default });
        await queryClient.invalidateQueries();
      }
    });
  }
}

if (!rootElement.innerHTML) {
  const root = ReactDOM.createRoot(rootElement);
  root.render(<RouterProvider router={router} />);
}
