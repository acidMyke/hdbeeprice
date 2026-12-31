import { MockApi } from '@/api/mocks/mock-api';

import { profileLookupHandler, SAMPLE_PROFILE } from './preview-mocks';
import { ProfileHighlights } from './profile-highlights';

const handlers = [profileLookupHandler];

export const Full = () => (
  <MockApi handlers={handlers} children={<ProfileHighlights username='Alex' profile={SAMPLE_PROFILE} />} />
);
export const Minimal = () => (
  <MockApi handlers={handlers} children={<ProfileHighlights profile={{ preferred_towns: [] }} />} />
);
