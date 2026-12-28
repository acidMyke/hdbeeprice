// Kept in the browser: skipping only postpones the profile form on this device, until the next day
const storageKey = (email: string) => `profile-skipped:${email.toLowerCase()}`;

const today = () => new Date().toDateString();

export function markProfileSkipped(email: string) {
  try {
    localStorage.setItem(storageKey(email), today());
  } catch {
    // Without storage the form is shown again at the next login
  }
}

export function hasSkippedProfileToday(email: string) {
  try {
    return localStorage.getItem(storageKey(email)) === today();
  } catch {
    return false;
  }
}
