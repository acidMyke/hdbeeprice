import { UpgradeNotice } from './upgrade-notice';

export const Demo = () => (
  <UpgradeNotice title='2 years of transactions is a Premium feature'>
    Your Free plan shows the last 6 months.
  </UpgradeNotice>
);

export const TitleOnly = () => <UpgradeNotice title='2 years of transactions is a Premium feature' />;

export const Narrow = () => (
  <div className='max-w-xs'>
    <UpgradeNotice title='2 years of transactions is a Premium feature'>
      Your Free plan shows the last 6 months.
    </UpgradeNotice>
  </div>
);
