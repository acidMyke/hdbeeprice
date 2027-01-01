import { delay } from 'msw';

import { getPutUserApiUserProfileMockHandler as mockSaveProfile } from '@/api/generated/msw/user/user.msw';
import { MockApi } from '@/api/mocks/mock-api';

import { profileLookupHandler, SAMPLE_PROFILE } from './preview-mocks';
import { ProfileForm } from './profile-form';

const handlers = [profileLookupHandler, mockSaveProfile(() => delay(1000).then(() => SAMPLE_PROFILE))];

export const Empty = () => <MockApi handlers={handlers} children={<ProfileForm submitLabel='Save' />} />;
export const Filled = () => (
  <MockApi handlers={handlers} children={<ProfileForm profile={SAMPLE_PROFILE} submitLabel='Save' />} />
);
