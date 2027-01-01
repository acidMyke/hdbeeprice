import { createFormHook } from '@tanstack/react-form';

import { CheckboxField } from '@/components/fields/checkbox-field';
import { CheckboxGroupField } from '@/components/fields/checkbox-group-field';
import { ChipsField } from '@/components/fields/chips-field';
import { ComboboxField } from '@/components/fields/combobox-field';
import { FormError } from '@/components/fields/form-error';
import {
  LookupCheckboxGroupField,
  LookupChipsField,
  LookupRadioGroupField,
  LookupSelectField,
} from '@/components/fields/lookup-fields';
import { NumberField } from '@/components/fields/number-field';
import { OtpField } from '@/components/fields/otp-field';
import { RadioGroupField } from '@/components/fields/radio-group-field';
import { SelectField } from '@/components/fields/select-field';
import { SubmitButton } from '@/components/fields/submit-button';
import { SwitchField } from '@/components/fields/switch-field';
import { TextField } from '@/components/fields/text-field';
import { TextareaField } from '@/components/fields/textarea-field';

import { fieldContext, formContext } from './form-context';

export const { useAppForm, withForm, withFieldGroup, useTypedAppFormContext, extendForm } = createFormHook({
  fieldContext,
  formContext,
  fieldComponents: {
    TextField,
    TextareaField,
    NumberField,
    SelectField,
    ComboboxField,
    CheckboxField,
    SwitchField,
    OtpField,
    RadioGroupField,
    CheckboxGroupField,
    ChipsField,
    LookupSelectField,
    LookupRadioGroupField,
    LookupCheckboxGroupField,
    LookupChipsField,
  },
  formComponents: {
    FormError,
    SubmitButton,
  },
});

export { fieldContext, formContext, useFieldContext, useFormContext } from './form-context';
