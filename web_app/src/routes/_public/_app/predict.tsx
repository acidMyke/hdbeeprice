import { noop } from '@tanstack/react-query';
import { createFileRoute } from '@tanstack/react-router';
import { useEffect, useRef, useState } from 'react';

import {
  getGetPredictApiPredictOptionsQueryOptions,
  useGetPredictApiPredictOptions,
  usePostPredictApiPredict,
} from '@/api/generated/client';
import type { EstimateResponse } from '@/api/generated/zod';
import { RecentSalesSection } from '@/features/market/recent-sales-section';
import { SAMPLE_RECENT_SALES } from '@/features/market/sample-data';
import { EstimateForm, isEstimateRefusal } from '@/features/predict/estimate-form';
import { EmptyResults, EstimateResults, PredictionError } from '@/features/predict/estimate-result';
import { queryClient } from '@/lib/query';

const SIDE_BY_SIDE_LAYOUT = '(min-width: 64rem)';

export const Route = createFileRoute('/_public/_app/predict')({
  component: PredictPage,
  loader: () => {
    void queryClient.query(getGetPredictApiPredictOptionsQueryOptions()).catch(noop);
  },
});

type Estimates = {
  current: EstimateResponse;
  previous: EstimateResponse | null;
};

function PredictPage() {
  const { data: options } = useGetPredictApiPredictOptions();
  const [estimates, setEstimates] = useState<Estimates | null>(null);
  const resultsRef = useRef<HTMLDivElement>(null);
  const estimate = usePostPredictApiPredict({
    mutation: {
      onSuccess: current =>
        setEstimates(last => ({
          current,
          previous: last?.current.block.id === current.block.id ? last.current : null,
        })),
    },
  });
  const isUnavailable = estimate.isError && !isEstimateRefusal(estimate.error);

  useEffect(() => {
    if (estimates && !window.matchMedia(SIDE_BY_SIDE_LAYOUT).matches) {
      resultsRef.current?.scrollIntoView({ behavior: 'smooth' });
    }
  }, [estimates]);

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
        <EstimateForm estimate={estimate} />

        <div ref={resultsRef} className='scroll-mt-20'>
          {isUnavailable && <PredictionError />}
          {!isUnavailable && !estimates && <EmptyResults accuracy={options?.model.accuracy} />}
          {!isUnavailable && estimates && (
            <EstimateResults
              key={estimates.current.block.id}
              result={estimates.current}
              previous={estimates.previous}
              recentSales={
                <RecentSalesSection
                  sales={SAMPLE_RECENT_SALES}
                  town={estimates.current.block.town}
                  flatType={estimates.current.inputs.flat_type}
                  estimatedPrice={estimates.current.estimated_price}
                />
              }
              nearbyAmenities={<></>}
            />
          )}
        </div>
      </div>
    </div>
  );
}
