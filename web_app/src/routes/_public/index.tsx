import { IconArrowRight, IconCalculator, IconChartBar, IconClock, IconMapPin, IconReceipt } from '@tabler/icons-react';
import type { Icon } from '@tabler/icons-react';
import { noop } from '@tanstack/react-query';
import { createFileRoute, Link } from '@tanstack/react-router';
import { cn } from 'cn';

import {
  getGetAuthApiAuthMeQueryOptions,
  getGetUserApiUserProfileQueryOptions,
  useGetAuthApiAuthMeSuspense,
  useGetUserApiUserProfile,
} from '@/api/generated/client';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { ProfileHighlights } from '@/features/profile/profile-highlights';
import { lookupQueryOptions } from '@/hooks/lookup';
import { queryClient } from '@/lib/query';

export const Route = createFileRoute('/_public/')({
  component: Home,
  loader: async () => {
    const { profile_completed } = await queryClient.query({
      ...getGetAuthApiAuthMeQueryOptions(),
      staleTime: 'static',
    });
    if (profile_completed) {
      // Never throws: without the profile the page falls back to the untailored version
      await Promise.all([
        queryClient.query(getGetUserApiUserProfileQueryOptions()).catch(noop),
        queryClient.query(lookupQueryOptions('household_type')).catch(noop),
      ]);
    }
  },
});

const STEPS = [
  {
    title: 'Enter the flat’s details',
    description: 'Choose the town and flat type, then add the floor area, storey range and lease start year.',
  },
  {
    title: 'We compare past resale sales',
    description: 'Our model learns from HDB resale transactions to work out what similar flats have sold for.',
  },
  {
    title: 'See your estimate',
    description: 'Get an estimated price, then compare it with recent sales of the same flat type in the same town.',
  },
];

// Counts match the HDB resale flat prices dataset on data.gov.sg (26 towns, 7 flat types).
const FACTS = [
  { value: '26', label: 'HDB towns covered' },
  { value: '7', label: 'flat types, from 1-room to multi-generation' },
  { value: 'data.gov.sg', label: 'official HDB resale transaction data' },
];

const FEATURES: { icon: Icon; title: string; description: string }[] = [
  {
    icon: IconCalculator,
    title: 'Resale price estimate',
    description:
      'Get an estimated resale price for any HDB flat in a few seconds, so you can judge whether an asking price is reasonable before viewings or negotiations.',
  },
  {
    icon: IconReceipt,
    title: 'Recent sales',
    description:
      'Compare the estimate with what flats of the same type in the same town sold for in the past 12 months.',
  },
  {
    icon: IconMapPin,
    title: 'Nearby amenities',
    description: 'See MRT stations, schools and other amenities around the flat on a map.',
  },
  {
    icon: IconChartBar,
    title: 'Compare towns',
    description: 'Compare the price per square metre across towns to understand value relative to size.',
  },
  {
    icon: IconClock,
    title: 'Up-to-date data',
    description: 'See when the data was last updated, so you know how current each estimate is.',
  },
];

function Home() {
  const { data: me } = useGetAuthApiAuthMeSuspense();
  // Right after registration the cached value is undefined, which would count as enabled
  const { data: profile } = useGetUserApiUserProfile({ query: { enabled: me.profile_completed === true } });

  return (
    <div className='flex flex-col'>
      {me.profile_completed && profile ? <ProfileHighlights username={me.username} profile={profile} /> : <Hero />}

      <section className='border-b bg-background'>
        <dl className='mx-auto grid w-full max-w-6xl gap-6 px-4 py-8 sm:grid-cols-3 sm:px-6'>
          {FACTS.map(fact => (
            <div key={fact.label} className='flex flex-col gap-1 sm:border-l sm:pl-6 sm:first:border-l-0 sm:first:pl-0'>
              <dt className='order-2 text-sm text-muted-foreground'>{fact.label}</dt>
              <dd className='order-1 font-heading text-2xl font-semibold text-primary'>{fact.value}</dd>
            </div>
          ))}
        </dl>
      </section>

      <section className='mx-auto flex w-full max-w-6xl flex-col gap-10 px-4 py-16 sm:px-6'>
        <div className='flex flex-col gap-2'>
          <h2 className='font-heading text-2xl font-semibold'>How it works</h2>
          <p className='text-muted-foreground'>Three steps from flat details to an estimated price.</p>
        </div>
        <ol className='relative grid gap-8 md:grid-cols-3'>
          <span
            aria-hidden
            className='absolute top-5 right-[calc(33.333%-1.5rem)] left-5 hidden h-px bg-primary/30 md:block'
          />
          {STEPS.map((step, index) => (
            <li key={step.title} className='relative flex flex-col gap-3'>
              <span className='flex size-10 items-center justify-center rounded-full bg-primary font-heading font-semibold text-primary-foreground shadow-sm ring-4 ring-background'>
                {index + 1}
              </span>
              <h3 className='font-heading text-lg font-medium'>{step.title}</h3>
              <p className='text-sm text-muted-foreground'>{step.description}</p>
            </li>
          ))}
        </ol>
      </section>

      <section className='border-y bg-muted/30'>
        <div className='mx-auto flex w-full max-w-6xl flex-col gap-8 px-4 py-16 sm:px-6'>
          <div className='flex flex-col gap-2'>
            <h2 className='font-heading text-2xl font-semibold'>What you can do</h2>
            <p className='text-muted-foreground'>Tools for home buyers, homeowners, property agents and investors.</p>
          </div>
          <div className='grid gap-4 sm:grid-cols-2 lg:grid-cols-3'>
            {FEATURES.map(({ icon: FeatureIcon, title, description }, index) => {
              const isMain = index === 0;
              return (
                <Card
                  key={title}
                  className={cn(
                    'transition-all hover:-translate-y-0.5 hover:shadow-md',
                    isMain &&
                      'bg-primary text-primary-foreground ring-primary sm:col-span-2 lg:col-span-1 lg:row-span-2',
                  )}
                >
                  <CardHeader className={cn(isMain && 'flex h-full flex-col justify-between gap-6')}>
                    <span
                      className={cn(
                        'mb-2 flex items-center justify-center rounded-lg',
                        isMain
                          ? 'size-14 bg-primary-foreground/15 text-primary-foreground'
                          : 'size-10 bg-primary/10 text-primary',
                      )}
                    >
                      <FeatureIcon className={isMain ? 'size-7' : 'size-5'} />
                    </span>
                    <div className='flex flex-col gap-1'>
                      <CardTitle className={cn(isMain && 'font-heading text-xl font-semibold')}>{title}</CardTitle>
                      <CardDescription className={cn(isMain && 'text-primary-foreground/80')}>
                        {description}
                      </CardDescription>
                    </div>
                    {isMain && (
                      <Link
                        to='/predict'
                        className='inline-flex w-fit items-center gap-1 text-sm font-medium underline-offset-4 hover:underline'
                      >
                        Try it now
                        <IconArrowRight className='size-4' />
                      </Link>
                    )}
                  </CardHeader>
                </Card>
              );
            })}
          </div>
        </div>
      </section>

      <section className='mx-auto w-full max-w-6xl px-4 py-16 sm:px-6'>
        <div className='relative overflow-hidden rounded-2xl bg-primary px-6 py-12 text-primary-foreground sm:px-12'>
          <HdbSkyline className='pointer-events-none absolute inset-x-0 bottom-0 h-12 w-full text-primary-foreground/10' />
          <div className='relative flex flex-col items-start gap-4 pb-4'>
            <h2 className='font-heading text-2xl font-semibold sm:text-3xl'>Ready to check a flat?</h2>
            <p className='max-w-2xl text-primary-foreground/80'>
              No account is needed. Enter the flat’s details and get an estimated price in a few seconds.
            </p>
            <Button size='lg' variant='secondary' render={<Link to='/predict' />} nativeButton={false}>
              Estimate a price
              <IconArrowRight data-icon='inline-end' />
            </Button>
          </div>
        </div>
      </section>

      <section className='mx-auto w-full max-w-6xl px-4 pb-10 sm:px-6'>
        <p className='border-t pt-6 text-xs text-muted-foreground'>
          Contains information from Resale Flat Prices accessed from data.gov.sg, which is made available under the
          terms of the Singapore Open Data Licence version 1.0. Estimates are not formal valuations.
        </p>
      </section>
    </div>
  );
}

function Hero() {
  return (
    <section className='relative overflow-hidden border-b bg-linear-to-b from-primary/10 via-primary/5 to-background'>
      <HdbSkyline className='pointer-events-none absolute inset-x-0 bottom-0 h-24 w-full text-primary/10' />
      <div className='relative mx-auto grid w-full max-w-6xl items-center gap-12 px-4 py-16 sm:px-6 sm:py-24 lg:grid-cols-[1.1fr_1fr]'>
        <div className='flex flex-col items-start gap-6'>
          <span className='rounded-full border border-primary/20 bg-background/80 px-3 py-1 text-xs font-medium text-primary'>
            HDB resale flats in Singapore
          </span>
          <h1 className='font-heading text-4xl font-semibold tracking-tight sm:text-5xl'>
            Know what an HDB flat is worth <span className='text-primary'>before you buy or sell</span>
          </h1>
          <p className='max-w-xl text-lg text-muted-foreground'>
            HDBeePrice estimates the resale price of a flat from its details, using past HDB resale transactions. Check
            whether an asking price is reasonable before you spend time on viewings or negotiations.
          </p>
          <div className='flex flex-wrap gap-3'>
            <Button size='lg' render={<Link to='/predict' />} nativeButton={false}>
              Estimate a price
              <IconArrowRight data-icon='inline-end' />
            </Button>
            <Button size='lg' variant='outline' render={<Link to='/about' />} nativeButton={false}>
              About us
            </Button>
          </div>
        </div>
        <EstimatePreview />
      </div>
    </section>
  );
}

/** Illustrative preview of an estimate result. The figures are sample values, not a real prediction. */
function EstimatePreview() {
  return (
    <div className='relative mx-auto w-full max-w-md' aria-label='Example of an estimate result'>
      <div aria-hidden className='absolute -inset-4 rounded-3xl bg-primary/10 blur-2xl' />
      <Card className='relative rotate-1 shadow-xl transition-transform hover:rotate-0'>
        <CardHeader className='gap-2'>
          <div className='flex items-center justify-between'>
            <CardDescription>Estimated resale price</CardDescription>
            <Badge variant='outline'>Sample</Badge>
          </div>
          <CardTitle className='font-heading text-4xl font-semibold text-primary'>$550,000</CardTitle>
          <p className='text-sm text-muted-foreground'>4 Room · Tampines · 92 sqm · storey 10 to 12</p>
        </CardHeader>
        <div className='flex flex-col gap-3 px-(--card-spacing)'>
          <div className='grid grid-cols-3 gap-3 border-t pt-4 text-sm'>
            <PreviewStat label='Price per sqm' value='$5,978' />
            <PreviewStat label='Remaining lease' value='68 years' />
            <PreviewStat label='Recent median' value='$538,000' />
          </div>
          <div className='flex flex-col gap-1.5 pt-1'>
            <div className='relative h-2 rounded-full bg-linear-to-r from-primary/15 to-primary/50'>
              <span className='absolute top-1/2 left-[56%] size-3.5 -translate-x-1/2 -translate-y-1/2 rounded-full border-2 border-background bg-primary shadow' />
            </div>
            <div className='flex justify-between text-xs text-muted-foreground'>
              <span>$489,000</span>
              <span>Recent sales range</span>
              <span>$598,000</span>
            </div>
          </div>
        </div>
      </Card>
    </div>
  );
}

function PreviewStat({ label, value }: { label: string; value: string }) {
  return (
    <div className='flex flex-col gap-0.5'>
      <span className='text-xs text-muted-foreground'>{label}</span>
      <span className='font-medium'>{value}</span>
    </div>
  );
}

// Heights and widths of the blocks in the decorative skyline, drawn left to right.
const SKYLINE_BLOCKS = [
  [60, 70],
  [110, 55],
  [85, 80],
  [140, 60],
  [95, 70],
  [125, 50],
  [70, 85],
  [150, 60],
  [100, 75],
  [130, 55],
  [80, 70],
  [115, 65],
  [145, 55],
  [90, 80],
  [120, 60],
  [75, 70],
] as const;

/** Decorative outline of HDB blocks, drawn with simple rectangles and window rows. */
function HdbSkyline({ className }: { className?: string }) {
  let x = 0;
  const blocks = SKYLINE_BLOCKS.map(([height, width]) => {
    const block = { x, height, width };
    x += width + 8;
    return block;
  });

  return (
    <svg aria-hidden viewBox={`0 0 ${x} 160`} preserveAspectRatio='xMidYMax slice' className={className}>
      {blocks.map(block => (
        <g key={block.x}>
          <rect
            x={block.x}
            y={160 - block.height}
            width={block.width}
            height={block.height}
            fill='currentColor'
            fillOpacity={0.6}
          />
          {Array.from({ length: Math.floor((block.height - 12) / 14) }, (_, row) => (
            <rect
              key={row}
              x={block.x + 6}
              y={160 - block.height + 10 + row * 14}
              width={block.width - 12}
              height={4}
              fill='currentColor'
            />
          ))}
        </g>
      ))}
    </svg>
  );
}
