import type { EstimateInput, EstimateResult } from './types';

// TODO: replace with the real prediction API once the backend endpoint exists.
// Everything returned here is placeholder data so the page layout can be reviewed.
export async function getSampleEstimate(input: EstimateInput): Promise<EstimateResult> {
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
