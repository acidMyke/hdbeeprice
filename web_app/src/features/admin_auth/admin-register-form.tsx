import { useState } from 'react';

type AdminRegisterFormProps = {
  navigateToDash: () => any;
};

export function AdminRegisterForm({ navigateToDash }: AdminRegisterFormProps) {
  const [step, setStep] = useState<0 | 1 | 2>(0);

  if (step === 2) {
    return <StepTwoForm navigateToDash={navigateToDash} />;
  }

  if (step === 1) {
    return <StepOneForm />;
  }

  return <StepZeroForm />;
}

function StepZeroForm() {
  return <></>;
}

function StepOneForm() {
  return <></>;
}

function StepTwoForm({ navigateToDash }: AdminRegisterFormProps) {
  return <></>;
}
