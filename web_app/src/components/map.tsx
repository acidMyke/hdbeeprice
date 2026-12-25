import 'maplibre-gl/dist/maplibre-gl.css';
import type { ComponentProps } from 'react';
import Map, { NavigationControl } from 'react-map-gl/maplibre';

import { cn } from '@/lib/utils';

type MapStyle = ComponentProps<typeof Map>['mapStyle'];

/** Token-free OpenStreetMap raster basemap — swap for a OneMap style when wiring real data. */
const OSM_STYLE: MapStyle = {
  version: 8,
  sources: {
    osm: {
      type: 'raster',
      tiles: ['https://tile.openstreetmap.org/{z}/{x}/{y}.png'],
      tileSize: 256,
      attribution: '&copy; OpenStreetMap contributors',
    },
  },
  layers: [{ id: 'osm', type: 'raster', source: 'osm' }],
};

/** Centered on Singapore. */
const DEFAULT_VIEW = { longitude: 103.8198, latitude: 1.3521, zoom: 10.5 } as const;

export type AppMapProps = ComponentProps<typeof Map> & { className?: string };

/**
 * Minimal MapLibre GL map. Sizes itself to its container (default `h-96`),
 * ships a token-free OSM basemap and a navigation control. Pass `mapStyle`,
 * `initialViewState` or any `react-map-gl` prop to override.
 */
export function AppMap({ className, mapStyle = OSM_STYLE, initialViewState, children, ...props }: AppMapProps) {
  return (
    <div className={cn('relative h-96 w-full overflow-hidden rounded-xl ring-1 ring-foreground/10', className)}>
      <Map
        mapStyle={mapStyle}
        initialViewState={initialViewState ?? DEFAULT_VIEW}
        style={{ position: 'absolute', inset: 0 }}
        {...props}
      >
        <NavigationControl position='top-right' />
        {children}
      </Map>
    </div>
  );
}
