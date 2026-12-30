import type { AnyFormApi } from '@tanstack/react-form';

import { FieldError } from '@/components/ui/field';
import { useFormContext } from '@/hooks/form-context';
import { getApiErrorIssues } from '@/lib/api-error';
import type { ApiErrorIssue } from '@/lib/api-error';

function isAboutField(form: AnyFormApi, issue: ApiErrorIssue): issue is ApiErrorIssue & { field: string } {
  return issue.field !== null && Boolean(form.fieldInfo[issue.field]?.instance);
}

export function setApiFieldErrors(form: AnyFormApi, error: unknown) {
  const messages: Record<string, string[]> = {};
  for (const issue of getApiErrorIssues(error)) {
    if (isAboutField(form, issue)) {
      (messages[issue.field] ??= []).push(issue.message);
    }
  }

  for (const [field, onSubmit] of Object.entries(messages)) {
    form.setFieldMeta(field, meta => ({ ...meta, isTouched: true, errorMap: { ...meta.errorMap, onSubmit } }));
  }
}

export type FormErrorProps = {
  error: unknown;
};

export function FormError({ error }: FormErrorProps) {
  const form = useFormContext();
  if (!error) return null;

  return <FieldError errors={getApiErrorIssues(error).filter(issue => !isAboutField(form, issue))} />;
}
