import { createFileRoute } from '@tanstack/react-router';

import { PlaceholderPage } from '@/components/blocks/placeholder-page';

export const Route = createFileRoute('/_public/_app/account/review')({
  component: RouteComponent,
});

function RouteComponent() {
  return <PlaceholderPage title='Review' />;
}
