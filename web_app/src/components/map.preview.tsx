import { IconMapPin } from '@tabler/icons-react';
import { Marker } from 'react-map-gl/maplibre';

import { AppMap } from '@/components/map';

export const Demo = () => (
  <AppMap className='max-w-xl'>
    <Marker longitude={103.8198} latitude={1.3521} anchor='bottom'>
      <IconMapPin className='size-7 text-primary' />
    </Marker>
  </AppMap>
);
