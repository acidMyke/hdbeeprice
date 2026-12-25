import { IconChartLine, IconDatabase, IconLayoutDashboard } from '@tabler/icons-react';
import { linkOptions } from '@tanstack/react-router';

export const NAVIGATIONS = linkOptions([
  {
    to: '/',
    label: 'Home',
    showHeader: true,
    showFooter: true,
    requireAuth: false,
  },
  {
    to: '/about',
    label: 'About',
    showHeader: true,
    showFooter: true,
    requireAuth: false,
  },
  {
    to: '/predict',
    label: 'Predict',
    showHeader: true,
    showFooter: false,
    requireAuth: true,
  },
  {
    to: '/dashboard',
    label: 'Dashboard',
    showHeader: true,
    showFooter: false,
    requireAuth: true,
  },
  {
    to: '/history',
    label: 'History',
    showHeader: true,
    showFooter: false,
    requireAuth: true,
  },
  {
    to: '/insights',
    label: 'Insights',
    showHeader: true,
    showFooter: false,
    requireAuth: true,
  },
  {
    to: '/future-price',
    label: 'Future Price',
    showHeader: true,
    showFooter: false,
    requireAuth: true,
  },
  {
    to: '/plans',
    label: 'Plans',
    showHeader: true,
    showFooter: false,
    requireAuth: true,
  },
]);

export const PUBLIC_AUTH_NAVIGATIONS = linkOptions([
  {
    to: '/login',
    label: 'Login',
    showHeader: false,
    showFooter: false,
  },
  {
    to: '/register',
    label: 'Register',
    showHeader: false,
    showFooter: false,
  },
]);

export const APP_ACCOUNT_NAVIGATIONS = linkOptions([
  {
    to: '/account',
    label: 'Account',
  },
  {
    to: '/account/property',
    label: 'Property',
  },
  {
    to: '/account/saved-estimates',
    label: 'Saved Estimates',
  },
  {
    to: '/account/review',
    label: 'Review',
  },
]);

export const ADMIN_NAVIGATIONS = linkOptions([
  {
    to: '/admin',
    label: 'Dashboard',
    icon: IconLayoutDashboard,
  },
  {
    to: '/admin/data-management',
    label: 'Data Management',
    icon: IconDatabase,
  },
  {
    to: '/admin/audit-log',
    label: 'Audit Log',
    icon: IconChartLine,
  },
]);
