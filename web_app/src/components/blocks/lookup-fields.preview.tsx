import { delay, HttpResponse } from 'msw';

import { getGetLookupApiLookupCategoryMockHandler as mockLookup } from '@/api/generated/msw/lookup/lookup.msw';
import type { LookupCategory, LookupValueResponse } from '@/api/generated/zod';
import { MockApi } from '@/api/mocks/mock-api';
import { useAppForm } from '@/hooks/form';

// @ts-ignore: only exists in this preview
const CATEGORY: LookupCategory = 'foo';

const VALUES: LookupValueResponse[] = [
  { code: 'a', label: 'Foo', is_active: true },
  { code: 'b', label: 'Bar', is_active: true },
  { code: 'old', label: 'Retired', is_active: false },
];

const loaded = [mockLookup(VALUES)];
const loading = [mockLookup(() => delay(4000).then(() => VALUES))];
const failing = [
  mockLookup(() => {
    throw new HttpResponse(null, { status: 500 });
  }),
];

function Fields() {
  const form = useAppForm({
    // The retired option only shows in the checkbox group, where it is selected
    defaultValues: { select: null as string | null, radio: null as string | null, checkbox: ['old'], chips: ['b'] },
  });

  return (
    <div className='flex max-w-md flex-col gap-6'>
      <form.AppField name='select' children={field => <field.LookupSelectField label='Select' category={CATEGORY} />} />
      <form.AppField
        name='radio'
        children={field => <field.LookupRadioGroupField label='Radio' category={CATEGORY} />}
      />
      <form.AppField
        name='checkbox'
        children={field => <field.LookupCheckboxGroupField label='Checkbox' category={CATEGORY} />}
      />
      <form.AppField
        name='chips'
        children={field => <field.LookupChipsField label='Chips' addLabel='Add option' category={CATEGORY} max={2} />}
      />
    </div>
  );
}

export const Loaded = () => <MockApi handlers={loaded} children={<Fields />} />;
export const Loading = () => <MockApi handlers={loading} children={<Fields />} />;
export const Failing = () => <MockApi handlers={failing} children={<Fields />} />;
