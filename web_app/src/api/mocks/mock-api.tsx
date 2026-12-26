import type { HttpHandler } from 'msw';

export async function startNetwork(handlers: HttpHandler[] = []) {
  const { network } = await import('virtual:msw');
  if (network.readyState === 0) {
    network.configure({ handlers, onUnhandledFrame: 'bypass' });
    await network.enable();
  }
  return network;
}
