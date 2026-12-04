import { createFileRoute } from '@tanstack/react-router'

export const Route = createFileRoute('/_public/verify-otp')({
  component: RouteComponent,
})

function RouteComponent() {
  return <div>Hello "/_public/verify-otp"!</div>
}
