import { noop } from '@tanstack/react-query';
import { createFileRoute } from '@tanstack/react-router';

import { getGetMarketApiMarketTransactionsQueryOptions } from '@/api/generated/client';
import { TransactionFilters } from '@/features/market/schmea';
import { TransactionHistory } from '@/features/market/transaction-history';
import { queryClient } from '@/lib/query';

export const Route = createFileRoute('/_public/_app/history')({
  component: HistoryPage,
  validateSearch: TransactionFilters,
  loaderDeps: ({ search }) => search,
  loader: ({ deps }) => {
    if (deps.street) {
      void queryClient.query(getGetMarketApiMarketTransactionsQueryOptions(deps)).catch(noop);
    }
  },
});

function HistoryPage() {
  const filters = Route.useSearch();
  const navigate = Route.useNavigate();

  return (
    <div className='mx-auto flex w-full max-w-6xl flex-col gap-6 px-4 py-8 sm:px-6'>
      <h1 className='font-heading text-3xl font-semibold'>Transaction history</h1>
      <TransactionHistory filters={filters} onFiltersChange={search => void navigate({ search, resetScroll: false })} />
    </div>
  );
}
