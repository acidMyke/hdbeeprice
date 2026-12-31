import { delay, HttpResponse } from 'msw';

import { getGetLookupApiLookupCategoryMockHandler as mockLookup } from '@/api/generated/msw/lookup/lookup.msw';
import { getPutUserApiUserProfileMockHandler as mockSaveProfile } from '@/api/generated/msw/user/user.msw';
import { MockApi } from '@/api/mocks/mock-api';

import { profileLookupHandler, SAMPLE_PROFILE } from './preview-mocks';
import { ProfileForm } from './profile-form';

const saves = [profileLookupHandler, mockSaveProfile(() => delay(1000).then(() => SAMPLE_PROFILE))];
const failsToSave = [
  profileLookupHandler,
  mockSaveProfile(() => {
    throw new HttpResponse(null, { status: 500 });
  }),
];
const failsToLoad = [
  mockLookup(() => {
    throw new HttpResponse(null, { status: 500 });
  }),
];

export const Empty = () => <MockApi handlers={saves} children={<ProfileForm submitLabel='Save' />} />;
export const Filled = () => (
  <MockApi handlers={saves} children={<ProfileForm profile={SAMPLE_PROFILE} submitLabel='Save' />} />
);
export const SaveFails = () => (
  <MockApi handlers={failsToSave} children={<ProfileForm profile={SAMPLE_PROFILE} submitLabel='Save' />} />
);
export const LoadFails = () => <MockApi handlers={failsToLoad} children={<ProfileForm submitLabel='Save' />} />;
