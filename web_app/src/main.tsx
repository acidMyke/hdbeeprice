import { RouterProvider } from '@tanstack/react-router';
import ReactDOM from 'react-dom/client';

import { queryClient } from './lib/query';
import { getRouter } from './router';

const router = getRouter();

const rootElement = document.getElementById('app')!;

if (import.meta.env.VITE_API_MOCKING === 'true') {
  const [{ startNetwork }, { default: handlers }] = await Promise.all([
    import('@/api/mocks/mock-api'),
    import('@/api/mocks/handlers'),
  ]);
  const network = await startNetwork(handlers);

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
