import { http, passthrough, type HttpHandler } from 'msw';

import { getGetAuthApiAuthMeMockHandler } from '@/api/generated/msw/auth/auth.msw';
import * as generatedHandlersModules from '@/api/generated/msw/index.msw';

const generatedHandlers = Object.values(generatedHandlersModules).flatMap(getMock => getMock());

function toPassthrough(handlerFactory: () => HttpHandler) {
  const handler = handlerFactory();
  const method = (handler.info.method as string).toLowerCase() as keyof typeof http;
  return http[method](handler.info.path, () => passthrough());
}

export default [
  toPassthrough(getGetAuthApiAuthMeMockHandler),
  /* keep generated handler to the end of this array */
  ...generatedHandlers,
] satisfies HttpHandler[];
