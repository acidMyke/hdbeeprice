import type { ComponentType } from 'react';

export { cn } from 'cn';

export function isComponentType(value: unknown): value is ComponentType<any> {
  if (typeof value === 'function') {
    return true;
  }

  if (typeof value === 'object' && value !== null && '$$typeof' in value) {
    return true;
  }

  return false;
}

export const formatDollars = (amount: number) => `$${amount.toLocaleString('en-SG')}`;

export const toTitleCase = (text: string) => text.toLowerCase().replace(/(^|[\s/-])\w/g, match => match.toUpperCase());
