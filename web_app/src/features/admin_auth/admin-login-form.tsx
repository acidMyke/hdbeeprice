import { useState } from 'react';

type AdminLoginFormProps = {
  navigateToDash: () => any;
};

export function AdminLoginForm({ navigateToDash }: AdminLoginFormProps) {
  const [step, setStep] = useState<0 | 1>(0);

  if (step === 1) {
    return <StepOneForm navigateToDash={navigateToDash} />;
  }

  return <StepZeroForm />;
}

function StepZeroForm() {
  return <></>;
}

function StepOneForm({ navigateToDash }: AdminLoginFormProps) {
  return <></>;
}
