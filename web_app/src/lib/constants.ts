import { IconDatabase, IconFlask, IconGitCompare, IconHome } from '@tabler/icons-react';
import { linkOptions } from '@tanstack/react-router';

export const PUBLIC_NAVIGATIONS = linkOptions([
  {
    to: '/',
    label: 'Home',
    showHeader: true,
    showFooter: true,
  },
  {
    to: '/predict',
    label: 'Predict',
    showHeader: true,
    showFooter: true,
  },
  {
    to: '/compare-town',
    label: 'Compare',
    showHeader: true,
    showFooter: true,
  },
  {
    to: '/about',
    label: 'About',
    showHeader: true,
    showFooter: true,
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

export const ADMIN_NAVIGATIONS = linkOptions([
  {
    to: '/admin',
    label: 'Dashboard',
    icon: IconHome,
  },
  {
    to: '/admin/data-management',
    label: 'Data Management',
    icon: IconDatabase,
  },
  {
    to: '/admin/training-studio',
    label: 'Training Studio',
    icon: IconFlask,
  },
  {
    to: '/admin/compare-and-deploy',
    label: 'Compare & Deploy',
    icon: IconGitCompare,
  },
]);
