import { Bar, BarChart, CartesianGrid, XAxis } from 'recharts';

import {
  type ChartConfig,
  ChartContainer,
  ChartLegend,
  ChartLegendContent,
  ChartTooltip,
  ChartTooltipContent,
} from '@/components/ui/chart';

const data = [
  { month: 'Jul', hdb: 498, condo: 1_120 },
  { month: 'Aug', hdb: 512, condo: 1_164 },
  { month: 'Sep', hdb: 505, condo: 1_201 },
  { month: 'Oct', hdb: 521, condo: 1_188 },
  { month: 'Nov', hdb: 534, condo: 1_245 },
  { month: 'Dec', hdb: 540, condo: 1_260 },
];

const config = {
  hdb: { label: 'HDB resale (S$k psf)', color: 'var(--chart-1)' },
  condo: { label: 'Condo (S$k psf)', color: 'var(--chart-2)' },
} satisfies ChartConfig;

export const Demo = () => (
  <ChartContainer config={config} className='h-64 w-full max-w-xl'>
    <BarChart accessibilityLayer data={data}>
      <CartesianGrid vertical={false} />
      <XAxis dataKey='month' tickLine={false} axisLine={false} tickMargin={8} />
      <ChartTooltip content={<ChartTooltipContent />} />
      <ChartLegend content={<ChartLegendContent />} />
      <Bar dataKey='hdb' fill='var(--color-hdb)' radius={4} />
      <Bar dataKey='condo' fill='var(--color-condo)' radius={4} />
    </BarChart>
  </ChartContainer>
);
