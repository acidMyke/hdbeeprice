import { toTitleCase } from '@/lib/utils';

// Flat type values follow the spelling used in the HDB resale flat prices dataset on data.gov.sg.
export const FLAT_TYPES = ['1 ROOM', '2 ROOM', '3 ROOM', '4 ROOM', '5 ROOM', 'EXECUTIVE', 'MULTI-GENERATION'] as const;

export type FlatType = (typeof FLAT_TYPES)[number];

export const FLAT_TYPE_OPTIONS = FLAT_TYPES.map(type => ({ value: type, label: toTitleCase(type) }));

// Storey ranges are grouped in threes in the dataset ("01 TO 03", "04 TO 06", ...).
export const STOREY_RANGE_OPTIONS = Array.from({ length: 17 }, (_, index) => {
  const low = String(index * 3 + 1).padStart(2, '0');
  const high = String(index * 3 + 3).padStart(2, '0');
  return { value: `${low} TO ${high}`, label: `${low} to ${high}` };
});

export const CURRENT_YEAR = new Date().getFullYear();
export const EARLIEST_LEASE_YEAR = 1960;
export const HDB_LEASE_YEARS = 99;
