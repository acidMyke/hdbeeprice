import { createFileRoute, Link, linkOptions } from '@tanstack/react-router';

export const Route = createFileRoute('/preview/')({
  component: RouteComponent,
});

const PREVIEW_PAGES = [
  {
    title: 'UI components',
    source: 'src/components/ui',
    link: linkOptions({ to: '/preview/components/ui' }),
  },
  {
    title: 'Blocks',
    source: 'src/components/blocks',
    link: linkOptions({ to: '/preview/components/blocks/{-$file}/{-$cname}' }),
  },
  {
    title: 'Features',
    source: 'src/features',
    link: linkOptions({ to: '/preview/features/{-$feature}/{-$file}/{-$cname}' }),
  },
];

function RouteComponent() {
  return (
    <div className='mx-auto flex w-full max-w-5xl flex-col gap-4 p-8'>
      <h1 className='text-xl font-bold'>Previews</h1>
      <ul className='flex flex-col gap-3'>
        {PREVIEW_PAGES.map(({ title, source, link }) => (
          <li key={title}>
            <Link {...link} className='font-medium underline underline-offset-4'>
              {title}
            </Link>
            <p className='text-sm text-muted-foreground'>{source}</p>
          </li>
        ))}
      </ul>
    </div>
  );
}
