import { toTitleCase } from '@/lib/utils';

// Town values follow the spelling used in the HDB resale flat prices dataset on data.gov.sg.
export const TOWNS = [
  'ANG MO KIO',
  'BEDOK',
  'BISHAN',
  'BUKIT BATOK',
  'BUKIT MERAH',
  'BUKIT PANJANG',
  'BUKIT TIMAH',
  'CENTRAL AREA',
  'CHOA CHU KANG',
  'CLEMENTI',
  'GEYLANG',
  'HOUGANG',
  'JURONG EAST',
  'JURONG WEST',
  'KALLANG/WHAMPOA',
  'MARINE PARADE',
  'PASIR RIS',
  'PUNGGOL',
  'QUEENSTOWN',
  'SEMBAWANG',
  'SENGKANG',
  'SERANGOON',
  'TAMPINES',
  'TOA PAYOH',
  'WOODLANDS',
  'YISHUN',
] as const;

export type Town = (typeof TOWNS)[number];

export const TOWN_OPTIONS = TOWNS.map(town => ({ value: town, label: toTitleCase(town) }));

export const isTown = (value: unknown): value is Town => TOWNS.some(town => town === value);
