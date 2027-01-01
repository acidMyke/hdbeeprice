import { useState } from 'react';

import type { ComboboxFieldProps } from '@/components/fields/combobox-field';
import { useAppForm } from '@/hooks/form';

const FRUITS = ['Apple', 'Banana', 'Blueberry', 'Grapes', 'Pineapple'].map(fruit => ({ value: fruit, label: fruit }));

function FruitField(props: Partial<ComboboxFieldProps>) {
  const form = useAppForm({ defaultValues: { fruit: '' } });

  return (
    <div className='max-w-xs'>
      <form.AppField
        name='fruit'
        validators={{ onBlur: ({ value }) => (value === '' ? 'Pick a fruit' : undefined) }}
        children={field => <field.ComboboxField label='Fruit' placeholder='Type a fruit' options={[]} {...props} />}
      />
    </div>
  );
}

export function Searchable() {
  const [search, setSearch] = useState('');

  return (
    <FruitField
      options={FRUITS.filter(fruit => fruit.value.toLowerCase().includes(search.toLowerCase()))}
      emptyMessage='No fruit matches this text'
      listHint={search === '' && 'Type to narrow the list'}
      onInputChange={setSearch}
    />
  );
}

export const Loading = () => <FruitField isLoading />;
export const NothingFound = () => <FruitField emptyMessage='No fruit matches this text' />;
export const NothingToList = () => <FruitField description='No arrow and no list until there are options' />;
