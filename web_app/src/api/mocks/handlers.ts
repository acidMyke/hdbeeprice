import { http, passthrough, type HttpHandler } from 'msw';

import {
  getGetAdminAuthApiAdminAuthMeMockHandler,
  getGetAdminAuthApiAdminAuthMeResponseMock,
} from '@/api/generated/msw/admin-auth/admin-auth.msw';
import { getGetAuthApiAuthMeMockHandler, getGetAuthApiAuthMeResponseMock } from '@/api/generated/msw/auth/auth.msw';
import * as generatedHandlersModules from '@/api/generated/msw/index.msw';

const generatedHandlers = Object.values(generatedHandlersModules).flatMap(getMock => getMock());

// oxlint-disable-next-line no-unused-vars
function toPassthrough(handlerFactory: () => HttpHandler) {
  const handler = handlerFactory();
  const method = (handler.info.method as string).toLowerCase() as keyof typeof http;
  return http[method](handler.info.path, () => passthrough());
}

const customHandlers: HttpHandler[] = [
  getGetAuthApiAuthMeMockHandler(
    getGetAuthApiAuthMeResponseMock({
      is_authenticated: false,
      ephemeral_purpose: null,
      username: null,
      email: null,
    }),
  ),
  getGetAdminAuthApiAdminAuthMeMockHandler(
    getGetAdminAuthApiAdminAuthMeResponseMock({
      is_authenticated: false,
    }),
  ),
];

export default [
  ...customHandlers,
  /* keep generated handler to the end of this array */
  ...generatedHandlers,
] satisfies HttpHandler[];
