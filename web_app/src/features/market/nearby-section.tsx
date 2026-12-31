import { IconMap, IconMapPin, IconSchool, IconToolsKitchen2, IconTrain, IconTrees } from '@tabler/icons-react';
import type { Icon } from '@tabler/icons-react';
import { useState } from 'react';

import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';

const AMENITY_RADIUS_KM = 1;

const AMENITY_TYPES = ['MRT station', 'School', 'Hawker centre', 'Park'] as const;
type AmenityType = (typeof AMENITY_TYPES)[number];

const AMENITY_ICONS: Record<AmenityType, Icon> = {
  'MRT station': IconTrain,
  'School': IconSchool,
  'Hawker centre': IconToolsKitchen2,
  'Park': IconTrees,
};

export type Amenity = {
  name: string;
  type: AmenityType;
  distanceKm: number;
};

type AmenityFilter = AmenityType | 'All';

export function NearbySection({ amenities }: { amenities: Amenity[] }) {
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

function AmenityIcon({ type }: { type: AmenityType }) {
  const TypeIcon = AMENITY_ICONS[type];
  return (
    <span className='flex size-7 items-center justify-center rounded-md bg-primary/10 text-primary'>
      <TypeIcon className='size-4' />
    </span>
  );
}
