import {
  IconAlertTriangle,
  IconArrowDown,
  IconArrowUp,
  IconChevronDown,
  IconClock,
  IconInfoCircle,
  IconMap,
  IconMapPin,
  IconReceipt,
  IconSchool,
  IconSelector,
  IconToolsKitchen2,
  IconTrain,
  IconTrees,
} from '@tabler/icons-react';
import type { Icon } from '@tabler/icons-react';
import { createFileRoute } from '@tanstack/react-router';
import { useMemo, useState } from 'react';

import type { SelectOption } from '@/components/fields/select-field';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { useAppForm } from '@/hooks/form';

export const Route = createFileRoute('/_public/_app/predict')({
  component: PredictPage,
});

// Town and flat type values follow the spelling used in the HDB resale flat prices dataset on data.gov.sg.
const TOWNS = [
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

const FLAT_TYPES = ['1 ROOM', '2 ROOM', '3 ROOM', '4 ROOM', '5 ROOM', 'EXECUTIVE', 'MULTI-GENERATION'] as const;

type Town = (typeof TOWNS)[number];
type FlatType = (typeof FLAT_TYPES)[number];

const toTitleCase = (text: string) => text.toLowerCase().replace(/(^|[\s/-])\w/g, match => match.toUpperCase());

const TOWN_OPTIONS: SelectOption<Town>[] = TOWNS.map(town => ({ value: town, label: toTitleCase(town) }));
const FLAT_TYPE_OPTIONS: SelectOption<FlatType>[] = FLAT_TYPES.map(type => ({ value: type, label: toTitleCase(type) }));

// Storey ranges are grouped in threes in the dataset ("01 TO 03", "04 TO 06", ...).
const STOREY_RANGE_OPTIONS: SelectOption[] = Array.from({ length: 17 }, (_, index) => {
  const low = String(index * 3 + 1).padStart(2, '0');
  const high = String(index * 3 + 3).padStart(2, '0');
  return { value: `${low} TO ${high}`, label: `${low} to ${high}` };
});

const CURRENT_YEAR = new Date().getFullYear();
const EARLIEST_LEASE_YEAR = 1960;
const HDB_LEASE_YEARS = 99;
const AMENITY_RADIUS_KM = 1;

type EstimateInput = {
  town: Town;
  flatType: FlatType;
  floorAreaSqm: number;
  storeyRange: string;
  leaseStartYear: number;
};

type RecentSale = {
  month: string;
  block: string;
  street: string;
  storeyRange: string;
  floorAreaSqm: number;
  price: number;
};

const AMENITY_TYPES = ['MRT station', 'School', 'Hawker centre', 'Park'] as const;
type AmenityType = (typeof AMENITY_TYPES)[number];

const AMENITY_ICONS: Record<AmenityType, Icon> = {
  'MRT station': IconTrain,
  'School': IconSchool,
  'Hawker centre': IconToolsKitchen2,
  'Park': IconTrees,
};

type Amenity = {
  name: string;
  type: AmenityType;
  distanceKm: number;
};

type EstimateResult = {
  input: EstimateInput;
  estimatedPrice: number;
  /** null when the date of the latest data update is not available (US12, 2a) */
  dataLastUpdated: string | null;
  /** resale transactions in the same town and flat type over the past 12 months (US06) */
  recentSales: RecentSale[];
  /** amenities within AMENITY_RADIUS_KM of the flat (US08) */
  nearbyAmenities: Amenity[];
};

// TODO: replace with the real prediction API once the backend endpoint exists.
// Everything returned here is placeholder data so the page layout can be reviewed.
async function getSampleEstimate(input: EstimateInput): Promise<EstimateResult> {
  return {
    input,
    estimatedPrice: 550_000,
    dataLastUpdated: 'DD Mmm YYYY',
    recentSales: [
      {
        month: '2026-10',
        block: 'XXX',
        street: 'SAMPLE STREET',
        storeyRange: '10 TO 12',
        floorAreaSqm: 92,
        price: 545_000,
      },
      {
        month: '2026-08',
        block: 'XXX',
        street: 'SAMPLE STREET',
        storeyRange: '04 TO 06',
        floorAreaSqm: 91,
        price: 512_000,
      },
      {
        month: '2026-06',
        block: 'XXX',
        street: 'SAMPLE AVENUE',
        storeyRange: '13 TO 15',
        floorAreaSqm: 104,
        price: 598_000,
      },
      {
        month: '2026-03',
        block: 'XXX',
        street: 'SAMPLE AVENUE',
        storeyRange: '07 TO 09',
        floorAreaSqm: 93,
        price: 538_000,
      },
      {
        month: '2026-01',
        block: 'XXX',
        street: 'SAMPLE ROAD',
        storeyRange: '01 TO 03',
        floorAreaSqm: 84,
        price: 489_000,
      },
    ],
    nearbyAmenities: [
      { name: 'Sample MRT Station', type: 'MRT station', distanceKm: 0.4 },
      { name: 'Sample Primary School', type: 'School', distanceKm: 0.3 },
      { name: 'Sample Secondary School', type: 'School', distanceKm: 0.8 },
      { name: 'Sample Hawker Centre', type: 'Hawker centre', distanceKm: 0.6 },
    ],
  };
}

const formatPrice = (value: number) =>
  new Intl.NumberFormat('en-SG', { style: 'currency', currency: 'SGD', maximumFractionDigits: 0 }).format(value);

const median = (values: number[]) => {
  const sorted = [...values].sort((a, b) => a - b);
  const middle = Math.floor(sorted.length / 2);
  return sorted.length % 2 === 0 ? (sorted[middle - 1] + sorted[middle]) / 2 : sorted[middle];
};

type PredictionState =
  | { status: 'idle' }
  | { status: 'success'; result: EstimateResult; id: number }
  | { status: 'error' };

function PredictPage() {
  const [prediction, setPrediction] = useState<PredictionState>({ status: 'idle' });

  const form = useAppForm({
    defaultValues: {
      town: null as Town | null,
      flatType: null as FlatType | null,
      floorAreaSqm: null as number | null,
      storeyRange: null as string | null,
      leaseStartYear: null as number | null,
    },
    onSubmit: async ({ value }) => {
      if (
        value.town === null ||
        value.flatType === null ||
        value.floorAreaSqm === null ||
        value.storeyRange === null ||
        value.leaseStartYear === null
      ) {
        return;
      }
      try {
        const result = await getSampleEstimate({
          town: value.town,
          flatType: value.flatType,
          floorAreaSqm: value.floorAreaSqm,
          storeyRange: value.storeyRange,
          leaseStartYear: value.leaseStartYear,
        });
        setPrediction({ status: 'success', result, id: Date.now() });
      } catch {
        // US01 6b: the prediction cannot be generated
        setPrediction({ status: 'error' });
      }
    },
  });

  return (
    <div className='flex flex-col'>
      <section className='border-b bg-linear-to-b from-primary/10 via-primary/5 to-background'>
        <div className='mx-auto flex w-full max-w-6xl flex-col gap-2 px-4 pt-10 pb-8 sm:px-6'>
          <span className='w-fit rounded-full border border-primary/20 bg-background/80 px-3 py-1 text-xs font-medium text-primary'>
            HDB resale flats
          </span>
          <h1 className='font-heading text-3xl font-semibold sm:text-4xl'>Property Price Prediction</h1>
          <p className='max-w-2xl text-muted-foreground'>
            Enter the details of an HDB flat to see its estimated resale price, based on past HDB resale transactions.
          </p>
        </div>
      </section>

      <div className='mx-auto grid w-full max-w-6xl gap-6 px-4 py-8 sm:px-6 lg:grid-cols-[minmax(0,22rem)_minmax(0,1fr)]'>
        <Card className='h-fit shadow-sm lg:sticky lg:top-20'>
          <CardHeader>
            <CardTitle className='font-heading text-lg font-semibold'>Flat details</CardTitle>
            <CardDescription>All fields are required.</CardDescription>
          </CardHeader>
          <CardContent>
            <form
              className='flex flex-col gap-4'
              noValidate
              onSubmit={event => {
                event.preventDefault();
                void form.handleSubmit();
              }}
            >
              <form.AppField
                name='town'
                validators={{ onSubmit: ({ value }) => (value === null ? 'Select a town' : undefined) }}
                children={field => (
                  <field.SelectField label='Town' placeholder='Select a town' options={TOWN_OPTIONS} />
                )}
              />
              <form.AppField
                name='flatType'
                validators={{ onSubmit: ({ value }) => (value === null ? 'Select a flat type' : undefined) }}
                children={field => (
                  <field.SelectField label='Flat type' placeholder='Select a flat type' options={FLAT_TYPE_OPTIONS} />
                )}
              />
              <form.AppField
                name='floorAreaSqm'
                validators={{
                  onSubmit: ({ value }) => {
                    if (value === null) return 'Enter the floor area';
                    if (value < 20 || value > 300) return 'Enter a floor area between 20 and 300 sqm';
                    return undefined;
                  },
                }}
                children={field => (
                  <field.NumberField label='Floor area (sqm)' placeholder='e.g. 92' min={20} max={300} />
                )}
              />
              <form.AppField
                name='storeyRange'
                validators={{ onSubmit: ({ value }) => (value === null ? 'Select a storey range' : undefined) }}
                children={field => (
                  <field.SelectField
                    label='Storey range'
                    placeholder='Select a storey range'
                    options={STOREY_RANGE_OPTIONS}
                  />
                )}
              />
              <form.AppField
                name='leaseStartYear'
                validators={{
                  onSubmit: ({ value }) => {
                    if (value === null) return 'Enter the lease start year';
                    if (!Number.isInteger(value) || value < EARLIEST_LEASE_YEAR || value > CURRENT_YEAR) {
                      return `Enter a year between ${EARLIEST_LEASE_YEAR} and ${CURRENT_YEAR}`;
                    }
                    return undefined;
                  },
                }}
                children={field => (
                  <field.NumberField
                    label='Lease start year'
                    description='The year the flat’s 99-year lease began.'
                    placeholder='e.g. 1995'
                    min={EARLIEST_LEASE_YEAR}
                    max={CURRENT_YEAR}
                    step={1}
                  />
                )}
              />
              <form.AppForm>
                <form.SubmitButton size='lg' pendingLabel='Predicting...'>
                  Predict Price
                </form.SubmitButton>
              </form.AppForm>
            </form>
          </CardContent>
        </Card>

        {prediction.status === 'idle' && <EmptyResults />}
        {prediction.status === 'error' && <PredictionError />}
        {prediction.status === 'success' && <EstimateResults key={prediction.id} result={prediction.result} />}
      </div>
    </div>
  );
}

function EmptyResults() {
  return (
    <div className='flex min-h-64 flex-col items-center justify-center gap-3 rounded-xl border border-dashed border-primary/30 bg-primary/5 p-8 text-center'>
      <span className='flex size-12 items-center justify-center rounded-full bg-primary/10 text-primary'>
        <IconReceipt className='size-6' />
      </span>
      <p className='font-heading text-lg font-medium'>Your estimate will appear here</p>
      <p className='max-w-sm text-sm text-muted-foreground'>
        Fill in the flat details and select Predict Price to see the estimated resale price.
      </p>
    </div>
  );
}

function PredictionError() {
  return (
    <div
      role='alert'
      className='flex min-h-64 flex-col items-center justify-center gap-2 rounded-xl border border-destructive/40 bg-destructive/5 p-8 text-center'
    >
      <IconAlertTriangle className='size-6 text-destructive' />
      <p className='font-heading text-lg font-medium'>The price prediction is unavailable right now</p>
      <p className='max-w-sm text-sm text-muted-foreground'>
        Something went wrong while generating the estimate. Please try again later.
      </p>
    </div>
  );
}

function EstimateResults({ result }: { result: EstimateResult }) {
  const { input } = result;
  const remainingLease = HDB_LEASE_YEARS - (CURRENT_YEAR - input.leaseStartYear);
  const pricePerSqm = result.estimatedPrice / input.floorAreaSqm;
  const [showRecentSales, setShowRecentSales] = useState(false);
  const [showAmenities, setShowAmenities] = useState(false);

  return (
    <div className='flex flex-col gap-6'>
      <div
        role='note'
        className='flex items-start gap-2 rounded-lg border border-dashed bg-muted/50 px-4 py-3 text-sm text-muted-foreground'
      >
        <IconInfoCircle className='mt-0.5 size-4 shrink-0' />
        <span>
          <strong className='text-foreground'>Sample data.</strong> The prediction model and resale data are not
          connected yet, so the figures below are placeholders that show how the results will be laid out.
        </span>
      </div>

      {/* US01: estimated price */}
      <Card className='bg-linear-to-br from-primary/10 via-card to-card shadow-md ring-primary/20'>
        <CardHeader>
          <CardDescription>Estimated resale price</CardDescription>
          <CardTitle className='font-heading text-5xl font-semibold tracking-tight text-primary'>
            {formatPrice(result.estimatedPrice)}
          </CardTitle>
          <p className='text-sm text-muted-foreground'>
            {toTitleCase(input.flatType)} · {toTitleCase(input.town)} · {input.floorAreaSqm} sqm
          </p>
        </CardHeader>
        <CardContent className='gap-4'>
          <dl className='grid grid-cols-2 gap-x-6 gap-y-3 border-t pt-4 text-sm sm:grid-cols-3'>
            <Detail label='Town' value={toTitleCase(input.town)} />
            <Detail label='Flat type' value={toTitleCase(input.flatType)} />
            <Detail label='Floor area' value={`${input.floorAreaSqm} sqm`} />
            <Detail label='Storey range' value={input.storeyRange.toLowerCase()} />
            <Detail label='Lease start year' value={String(input.leaseStartYear)} />
            <Detail label='Remaining lease' value={`About ${Math.max(remainingLease, 0)} years`} />
            <Detail label='Price per sqm' value={formatPrice(pricePerSqm)} />
          </dl>
          {/* US12: data freshness and disclaimer, directly below the estimate */}
          <EstimateNotice dataLastUpdated={result.dataLastUpdated} />
        </CardContent>
      </Card>

      <div className='flex flex-wrap gap-3'>
        <Button
          variant={showRecentSales ? 'secondary' : 'outline'}
          aria-expanded={showRecentSales}
          onClick={() => setShowRecentSales(open => !open)}
        >
          <IconReceipt data-icon='inline-start' />
          Compare with recent sales
        </Button>
        <Button
          variant={showAmenities ? 'secondary' : 'outline'}
          aria-expanded={showAmenities}
          onClick={() => setShowAmenities(open => !open)}
        >
          <IconMap data-icon='inline-start' />
          Nearby amenities
        </Button>
      </div>

      {showRecentSales && <RecentSales result={result} />}
      {showAmenities && <NearbyAmenities amenities={result.nearbyAmenities} />}
    </div>
  );
}

function EstimateNotice({ dataLastUpdated }: { dataLastUpdated: string | null }) {
  const [showDetails, setShowDetails] = useState(false);

  return (
    <div className='flex flex-col gap-2 rounded-lg bg-muted/50 px-4 py-3 text-sm text-muted-foreground'>
      <p className='flex items-center gap-2'>
        <IconClock className='size-4 shrink-0' />
        {dataLastUpdated ? `Data last updated: ${dataLastUpdated}` : 'Data update date unavailable'}
      </p>
      <p>
        This estimate is indicative only. It is based on past HDB resale transactions and is not a formal valuation.
      </p>
      <button
        type='button'
        className='flex w-fit items-center gap-1 font-medium text-foreground underline-offset-4 hover:underline'
        aria-expanded={showDetails}
        onClick={() => setShowDetails(open => !open)}
      >
        Learn more
        <IconChevronDown
          className={showDetails ? 'size-4 rotate-180 transition-transform' : 'size-4 transition-transform'}
        />
      </button>
      {showDetails && (
        <div className='flex flex-col gap-2 border-t pt-2'>
          <p>
            <strong className='text-foreground'>What the estimate is based on:</strong> a model trained on past HDB
            resale transactions from data.gov.sg, using the town, flat type, floor area, storey range and lease start
            year you entered.
          </p>
          <p>
            <strong className='text-foreground'>Limitations:</strong> the estimate does not consider the flat’s
            condition, renovation, view, facing or exact position within the town, and prices may have changed since the
            data was last updated. Actual selling prices can differ from the estimate.
          </p>
          <p>For a formal valuation, consult a licensed appraiser.</p>
        </div>
      )}
    </div>
  );
}

type SortKey = 'month' | 'floorAreaSqm' | 'price';
type Sort = { key: SortKey; direction: 'asc' | 'desc' };

function RecentSales({ result }: { result: EstimateResult }) {
  const { input, recentSales } = result;
  const [sort, setSort] = useState<Sort>({ key: 'month', direction: 'desc' });

  const sortedSales = useMemo(() => {
    const factor = sort.direction === 'asc' ? 1 : -1;
    return [...recentSales].sort((a, b) => {
      const left = a[sort.key];
      const right = b[sort.key];
      if (typeof left === 'string' && typeof right === 'string') return left.localeCompare(right) * factor;
      return ((left as number) - (right as number)) * factor;
    });
  }, [recentSales, sort]);

  const toggleSort = (key: SortKey) =>
    setSort(current =>
      current.key === key
        ? { key, direction: current.direction === 'asc' ? 'desc' : 'asc' }
        : { key, direction: key === 'month' ? 'desc' : 'asc' },
    );

  return (
    <Card>
      <CardHeader>
        <CardTitle className='flex items-center gap-2'>
          <IconReceipt className='size-4' />
          Recent sales
          <Badge variant='outline'>Sample</Badge>
        </CardTitle>
        <CardDescription>
          {toTitleCase(input.flatType)} flats sold in {toTitleCase(input.town)} in the past 12 months.
        </CardDescription>
      </CardHeader>
      <CardContent>
        {recentSales.length === 0 ? (
          <p className='rounded-lg border border-dashed px-4 py-6 text-center text-sm text-muted-foreground'>
            No recent sales found for this town and flat type.
          </p>
        ) : (
          <>
            <PriceComparisonBar
              estimate={result.estimatedPrice}
              median={median(recentSales.map(sale => sale.price))}
              prices={recentSales.map(sale => sale.price)}
            />
            <Table>
              <TableHeader>
                <TableRow>
                  <SortableHead label='Month' sortKey='month' sort={sort} onSort={toggleSort} />
                  <TableHead>Block</TableHead>
                  <TableHead>Street</TableHead>
                  <TableHead>Storey</TableHead>
                  <SortableHead
                    label='Floor area'
                    sortKey='floorAreaSqm'
                    sort={sort}
                    onSort={toggleSort}
                    align='right'
                  />
                  <SortableHead label='Resale price' sortKey='price' sort={sort} onSort={toggleSort} align='right' />
                </TableRow>
              </TableHeader>
              <TableBody>
                {sortedSales.map((sale, index) => (
                  <TableRow key={`${sale.month}-${sale.block}-${index}`}>
                    <TableCell>{sale.month}</TableCell>
                    <TableCell>{sale.block}</TableCell>
                    <TableCell>{sale.street}</TableCell>
                    <TableCell>{sale.storeyRange.toLowerCase()}</TableCell>
                    <TableCell className='text-right'>{sale.floorAreaSqm} sqm</TableCell>
                    <TableCell className='text-right'>{formatPrice(sale.price)}</TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </>
        )}
      </CardContent>
    </Card>
  );
}

function SortableHead({
  label,
  sortKey,
  sort,
  onSort,
  align = 'left',
}: {
  label: string;
  sortKey: SortKey;
  sort: Sort;
  onSort: (key: SortKey) => void;
  align?: 'left' | 'right';
}) {
  const isActive = sort.key === sortKey;
  const SortIcon = !isActive ? IconSelector : sort.direction === 'asc' ? IconArrowUp : IconArrowDown;

  return (
    <TableHead
      className={align === 'right' ? 'text-right' : undefined}
      aria-sort={isActive ? (sort.direction === 'asc' ? 'ascending' : 'descending') : 'none'}
    >
      <button
        type='button'
        className='inline-flex items-center gap-1 hover:text-foreground'
        onClick={() => onSort(sortKey)}
      >
        {label}
        <SortIcon className='size-3.5' />
      </button>
    </TableHead>
  );
}

type AmenityFilter = AmenityType | 'All';

function NearbyAmenities({ amenities }: { amenities: Amenity[] }) {
  const [filter, setFilter] = useState<AmenityFilter>('All');
  const shownTypes = filter === 'All' ? AMENITY_TYPES : [filter];
  const nearestFirst = [...amenities].sort((a, b) => a.distanceKm - b.distanceKm);

  return (
    <Card>
      <CardHeader>
        <CardTitle className='flex items-center gap-2'>
          <IconMap className='size-4' />
          Nearby amenities
          <Badge variant='outline'>Sample</Badge>
        </CardTitle>
        <CardDescription>
          MRT stations, schools, hawker centres and parks within {AMENITY_RADIUS_KM} km.
        </CardDescription>
      </CardHeader>
      <CardContent className='gap-4'>
        <div className='flex flex-wrap gap-2' role='group' aria-label='Filter amenities by type'>
          {(['All', ...AMENITY_TYPES] as const).map(type => (
            <Button
              key={type}
              size='sm'
              variant={filter === type ? 'default' : 'outline'}
              aria-pressed={filter === type}
              onClick={() => setFilter(type)}
            >
              {type}
            </Button>
          ))}
        </div>

        <div className='flex h-48 flex-col items-center justify-center gap-2 rounded-lg border border-dashed bg-muted/40 bg-[radial-gradient(var(--color-border)_1px,transparent_1px)] bg-size-[16px_16px] text-sm text-muted-foreground'>
          <span className='flex size-10 items-center justify-center rounded-full bg-primary text-primary-foreground shadow-md'>
            <IconMapPin className='size-5' />
          </span>
          Map coming soon
        </div>

        <div className='flex flex-col gap-4'>
          {shownTypes.map(type => {
            const ofType = nearestFirst.filter(amenity => amenity.type === type);
            return (
              <div key={type} className='flex flex-col gap-1'>
                <h3 className='flex items-center gap-2 text-sm font-medium'>
                  <AmenityIcon type={type} />
                  {type}
                </h3>
                {ofType.length === 0 ? (
                  <p className='text-sm text-muted-foreground'>None within {AMENITY_RADIUS_KM} km</p>
                ) : (
                  <ul className='flex flex-col divide-y rounded-lg border text-sm'>
                    {ofType.map(amenity => (
                      <li key={amenity.name} className='flex items-center justify-between px-3 py-2'>
                        <span>{amenity.name}</span>
                        <span className='text-muted-foreground'>{amenity.distanceKm.toFixed(1)} km</span>
                      </li>
                    ))}
                  </ul>
                )}
              </div>
            );
          })}
        </div>
      </CardContent>
    </Card>
  );
}

function Detail({ label, value }: { label: string; value: string }) {
  return (
    <div className='flex flex-col gap-0.5'>
      <dt className='text-muted-foreground'>{label}</dt>
      <dd className='font-medium'>{value}</dd>
    </div>
  );
}

function AmenityIcon({ type }: { type: AmenityType }) {
  const TypeIcon = AMENITY_ICONS[type];
  return (
    <span className='flex size-7 items-center justify-center rounded-md bg-primary/10 text-primary'>
      <TypeIcon className='size-4' />
    </span>
  );
}

/** US06: shows where the estimate and the median sit within the range of recent sale prices. */
function PriceComparisonBar({ estimate, median, prices }: { estimate: number; median: number; prices: number[] }) {
  const low = Math.min(...prices, estimate);
  const high = Math.max(...prices, estimate);
  const position = (value: number) => (high === low ? 50 : ((value - low) / (high - low)) * 100);

  return (
    <div className='flex flex-col gap-3 rounded-lg bg-muted/50 px-4 py-4 text-sm'>
      <div className='flex flex-wrap items-center gap-x-6 gap-y-2'>
        <span className='flex items-center gap-2'>
          <span className='size-3 rounded-full bg-primary' />
          Your estimate <strong className='text-foreground'>{formatPrice(estimate)}</strong>
        </span>
        <span className='flex items-center gap-2'>
          <span className='h-3 w-0.5 bg-foreground' />
          Median of {prices.length} recent sales <strong className='text-foreground'>{formatPrice(median)}</strong>
        </span>
      </div>
      <div className='relative mx-2 my-2 h-2 rounded-full bg-linear-to-r from-primary/15 to-primary/50'>
        {prices.map((price, index) => (
          <span
            key={`${price}-${index}`}
            className='absolute top-1/2 size-1.5 -translate-x-1/2 -translate-y-1/2 rounded-full bg-primary/60'
            style={{ left: `${position(price)}%` }}
          />
        ))}
        <span
          className='absolute top-1/2 h-5 w-0.5 -translate-x-1/2 -translate-y-1/2 bg-foreground'
          style={{ left: `${position(median)}%` }}
          title={`Median ${formatPrice(median)}`}
        />
        <span
          className='absolute top-1/2 size-4 -translate-x-1/2 -translate-y-1/2 rounded-full border-2 border-background bg-primary shadow'
          style={{ left: `${position(estimate)}%` }}
          title={`Your estimate ${formatPrice(estimate)}`}
        />
      </div>
      <div className='flex justify-between text-xs text-muted-foreground'>
        <span>Lowest {formatPrice(low)}</span>
        <span>Highest {formatPrice(high)}</span>
      </div>
    </div>
  );
}
