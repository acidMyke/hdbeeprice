import { createFileRoute } from '@tanstack/react-router';
import { useState } from 'react';

import { NearbySection } from '@/features/market/nearby-section';
import { RecentSalesSection } from '@/features/market/recent-sales-section';
import { EstimateForm } from '@/features/predict/estimate-form';
import { EmptyResults, EstimateResults, PredictionError } from '@/features/predict/estimate-result';
import { getSampleEstimate } from '@/features/predict/sample-estimate';
import type { EstimateInput, EstimateResult } from '@/features/predict/types';
import { isTown } from '@/lib/towns';
import type { Town } from '@/lib/towns';

export const Route = createFileRoute('/_public/_app/predict')({
  component: PredictPage,
  // Lets other pages open the form with a town already selected
  validateSearch: (search: Record<string, unknown>): { town?: Town } =>
    isTown(search.town) ? { town: search.town } : {},
});

type PredictionState =
  | { status: 'idle' }
  | { status: 'success'; result: EstimateResult; id: number }
  | { status: 'error' };

function PredictPage() {
  const { town } = Route.useSearch();
  const [prediction, setPrediction] = useState<PredictionState>({ status: 'idle' });

  const predict = async (input: EstimateInput) => {
    try {
      const result = await getSampleEstimate(input);
      setPrediction({ status: 'success', result, id: Date.now() });
    } catch {
      // US01 6b: the prediction cannot be generated
      setPrediction({ status: 'error' });
    }
  };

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
        <EstimateForm town={town} onSubmit={predict} />

        {prediction.status === 'idle' && <EmptyResults />}
        {prediction.status === 'error' && <PredictionError />}
        {prediction.status === 'success' && (
          <EstimateResults
            key={prediction.id}
            result={prediction.result}
            recentSales={
              <RecentSalesSection
                sales={prediction.result.recentSales}
                town={prediction.result.input.town}
                flatType={prediction.result.input.flatType}
                estimatedPrice={prediction.result.estimatedPrice}
              />
            }
            nearbyAmenities={<NearbySection amenities={prediction.result.nearbyAmenities} />}
          />
        )}
      </div>
    </div>
  );
}
