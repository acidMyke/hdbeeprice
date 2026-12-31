import type { FlatType } from '@/lib/hdb';
import type { Town } from '@/lib/towns';

export type EstimateInput = {
  town: Town;
  flatType: FlatType;
  floorAreaSqm: number;
  storeyRange: string;
  leaseStartYear: number;
};

// The market sections declare the props they need themselves, so that the two features stay independent.
// The predict route passes one to the other, which is where a mismatch fails the type check.
type EstimateSale = {
  month: string;
  block: string;
  street: string;
  storeyRange: string;
  floorAreaSqm: number;
  price: number;
};

type EstimateAmenity = {
  name: string;
  type: 'MRT station' | 'School' | 'Hawker centre' | 'Park';
  distanceKm: number;
};

export type EstimateResult = {
  input: EstimateInput;
  estimatedPrice: number;
  /** null when the date of the latest data update is not available (US12, 2a) */
  dataLastUpdated: string | null;
  /** resale transactions in the same town and flat type over the past 12 months (US06) */
  recentSales: EstimateSale[];
  /** amenities within 1 km of the flat (US08) */
  nearbyAmenities: EstimateAmenity[];
};
