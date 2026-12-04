import { RegisterPayload } from '@/api/generated/zod/auth';
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/card';
import { useAppForm } from '@/hooks/form';

export function PublicRegisterForm() {
  return <DetailsForm></DetailsForm>;
}

function DetailsForm() {
  const form = useAppForm({
    validators: {
      onChange: RegisterPayload,
    },
  });
  return (
    <Card className='mx-auto w-full max-w-sm'>
      <CardHeader>
        <CardTitle>Create an account</CardTitle>
      </CardHeader>
      <CardContent>
        <form action={() => form.handleSubmit()} className='flex flex-col gap-4'></form>
      </CardContent>
    </Card>
  );
}
