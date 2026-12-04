import { type HttpHandler } from 'msw';

import * as generatedHandlersModules from '@/api/generated/msw/index.msw';

import { getGetAuthApiAuthMeMockHandler } from '../generated/msw/auth/auth.msw';

const generatedHandlers = Object.values(generatedHandlersModules).flatMap(getMock => getMock());

export default [
  getGetAuthApiAuthMeMockHandler(() => ({ is_authenticated: false, email: 'test@email.com' })),
  ...generatedHandlers,
] satisfies HttpHandler[];
