import { ApiErrorResponse, HTTPValidationError } from '@/api/generated/zod';
import type { ApiErrorCode } from '@/api/generated/zod';

const FALLBACK_MESSAGE = 'Something went wrong. Please try again.';

export type ApiErrorIssue = {
  message: string;
  field: string | null;
  code: ApiErrorCode | null;
};

export function getApiErrorIssues(error: unknown): ApiErrorIssue[] {
  const body = error && typeof error === 'object' && 'info' in error ? error.info : null;

  const apiError = ApiErrorResponse.safeParse(body);
  if (apiError.success) {
    const { message, field, code } = apiError.data.detail;
    return [{ message, field: field ?? null, code }];
  }

  const validationError = HTTPValidationError.safeParse(body);
  if (validationError.success && validationError.data.detail?.length) {
    return validationError.data.detail.map(({ msg, loc }) => ({
      // Pydantic adds the prefix to the errors that our own validators raise
      message: msg.replace(/^Value error, /, ''),
      // ['body', 'email'] is about a field, ['body'] is about the whole form
      field: typeof loc[1] === 'string' ? loc[1] : null,
      code: null,
    }));
  }

  const detail = body && typeof body === 'object' && 'detail' in body ? body.detail : null;
  return [{ message: typeof detail === 'string' ? detail : FALLBACK_MESSAGE, field: null, code: null }];
}

export function getApiErrorMessage(error: unknown): string {
  return [...new Set(getApiErrorIssues(error).map(issue => issue.message))].join(' ');
}
