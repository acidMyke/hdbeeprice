import { useId, useRef, useState } from 'react';

import { useGetMarketApiMarketPlacesSearch } from '@/api/generated/client';
import type { PlaceSearchItem } from '@/api/generated/zod';
import {
  Combobox,
  ComboboxContent,
  ComboboxEmpty,
  ComboboxInput,
  ComboboxItem,
  ComboboxList,
} from '@/components/ui/combobox';
import { Field, FieldLabel } from '@/components/ui/field';
import { getApiErrorMessage } from '@/lib/api-error';
import { formatPlace } from '@/lib/format';
import { toTitleCase } from '@/lib/utils';

const MIN_SEARCH_LENGTH = 2;
const SEARCH_DELAY_MS = 300;

const describePlace = ({ postal_code, block, town }: PlaceSearchItem) =>
  [block ? postal_code : 'Whole street', toTitleCase(town)].filter(Boolean).join(', ');

type PlaceSearchProps = {
  placeName: string;
  onSelect: (place: PlaceSearchItem) => void;
};

export function PlaceSearch({ placeName, onSelect }: PlaceSearchProps) {
  const id = useId();
  const [isOpen, setIsOpen] = useState(false);
  const [typedText, setTypedText] = useState<string | null>(null);
  const [searchText, setSearchText] = useState('');
  const searchTimer = useRef<number>(undefined);

  const text = typedText?.trim() ?? '';
  const isSearchable = text.length >= MIN_SEARCH_LENGTH;
  const search = useGetMarketApiMarketPlacesSearch(
    { q: searchText },
    { query: { enabled: searchText.length >= MIN_SEARCH_LENGTH } },
  );
  const isLoading = isSearchable && (searchText !== text || search.isFetching);
  const places = isSearchable && !isLoading ? (search.data?.items ?? []) : [];

  let emptyMessage = 'Type a postal code, block or street';
  if (isLoading) {
    emptyMessage = 'Searching...';
  } else if (isSearchable) {
    emptyMessage = search.error ? getApiErrorMessage(search.error) : 'No HDB block or street found';
  }

  const changeText = (nextText: string) => {
    setTypedText(nextText);
    window.clearTimeout(searchTimer.current);
    searchTimer.current = window.setTimeout(setSearchText, SEARCH_DELAY_MS, nextText.trim());
  };

  return (
    <Field>
      <FieldLabel htmlFor={id}>Postal code, block or street</FieldLabel>
      <Combobox
        items={places}
        filter={null}
        autoHighlight
        itemToStringLabel={(place: PlaceSearchItem) => formatPlace(place)}
        open={isOpen}
        onOpenChange={setIsOpen}
        value={null}
        onValueChange={(place: PlaceSearchItem | null) => {
          if (!place) return;
          setTypedText(null);
          onSelect(place);
        }}
        inputValue={typedText ?? placeName}
        onInputValueChange={(nextText, { reason }) => {
          if (reason === 'input-change') changeText(nextText);
        }}
      >
        <ComboboxInput
          id={id}
          autoComplete='off'
          placeholder='e.g. 560123, 123 Ang Mo Kio or Ang Mo Kio Ave 6'
          showTrigger={false}
          onFocus={event => event.currentTarget.select()}
          onBlur={() => {
            if (placeName) setTypedText(null);
          }}
        />
        <ComboboxContent>
          <ComboboxEmpty>{emptyMessage}</ComboboxEmpty>
          <ComboboxList>
            {(place: PlaceSearchItem) => (
              <ComboboxItem key={`${place.block ?? ''} ${place.street_name}`} value={place}>
                <span className='flex flex-col'>
                  {formatPlace(place)}
                  <span className='text-muted-foreground'>{describePlace(place)}</span>
                </span>
              </ComboboxItem>
            )}
          </ComboboxList>
          {places.length > 0 && search.data?.has_more && (
            <p className='border-t px-2 py-1.5 text-center text-sm text-muted-foreground'>
              Keep typing to narrow the list
            </p>
          )}
        </ComboboxContent>
      </Combobox>
    </Field>
  );
}
