import { createFileRoute } from '@tanstack/react-router';

import { PlaceholderPage } from '@/components/blocks/placeholder-page';

export const Route = createFileRoute('/admin/_dash/audit-log')({
  component: RouteComponent,
});

function RouteComponent() {
  return <PlaceholderPage title='Audit Log' />;
}
