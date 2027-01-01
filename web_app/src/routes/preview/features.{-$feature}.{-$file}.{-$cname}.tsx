import { IconArrowLeft } from '@tabler/icons-react';
import { createFileRoute, Link, redirect } from '@tanstack/react-router';
import { type ComponentType } from 'react';

import { Button } from '@/components/ui/button';
import { Toaster } from '@/components/ui/sonner';

import { PreviewFrame } from './-preview-frame';

type PreviewModule = Record<string, ComponentType>;

const previewFiles = import.meta.glob<PreviewModule>('@/features/*/*.preview.tsx');

async function loadPreviews() {
  const entries = await Promise.all(
    Object.entries(previewFiles).map(async ([path, load]) => {
      const [feature, file] = path.replace('/src/features/', '').replace('.preview.tsx', '').split('/');
      return { feature, file, components: await load() };
    }),
  );
  return entries.sort((a, b) => a.feature.localeCompare(b.feature) || a.file.localeCompare(b.file));
}

export const Route = createFileRoute('/preview/features/{-$feature}/{-$file}/{-$cname}')({
  component: RouteComponent,
  loader: async ({ params: { feature, file, cname } }) => {
    const previews = await loadPreviews();
    const exists = previews.some(
      preview =>
        preview.feature === feature &&
        (!file || preview.file === file) &&
        (!cname || (preview.file === file && cname in preview.components)),
    );
    if (feature && !exists) {
      throw redirect({
        to: '/preview/features/{-$feature}/{-$file}/{-$cname}',
        params: { feature: undefined, file: undefined, cname: undefined },
      });
    }
    return previews;
  },
});

function RouteComponent() {
  const { feature, file, cname } = Route.useParams();
  const previews = Route.useLoaderData();
  const features = [...new Set(previews.map(preview => preview.feature))];

  const active = previews.find(preview => preview.feature === feature && preview.file === file);
  const Component = active && cname ? active.components[cname] : undefined;

  return (
    <div className='flex h-screen bg-neutral-50 text-neutral-900'>
      <nav aria-label='Feature previews' className='w-64 shrink-0 overflow-y-auto border-r bg-white p-3'>
        <Button size='sm' variant='ghost' className='mb-3' render={<Link to='/preview' />} nativeButton={false}>
          <IconArrowLeft data-icon='inline-start' />
          Back
        </Button>
        <div className='mb-3 px-2 text-xs font-bold tracking-wider text-neutral-500 uppercase'>
          Features ({features.length})
        </div>

        <div className='space-y-4'>
          {features.map(featureKey => (
            <section key={featureKey} className='space-y-1'>
              <h2 className='px-2.5 text-sm font-semibold'>{featureKey}</h2>
              {previews
                .filter(preview => preview.feature === featureKey)
                .map(({ file: fileKey, components }) => (
                  <div key={fileKey}>
                    <h3 className='truncate px-2.5 py-1.5 text-xs font-semibold'>{fileKey}</h3>
                    <ul className='ml-2.5 space-y-0.5 border-l border-neutral-200 pl-2'>
                      {Object.keys(components).map(name => (
                        <li key={name}>
                          <Link
                            to='/preview/features/{-$feature}/{-$file}/{-$cname}'
                            params={{ feature: featureKey, file: fileKey, cname: name }}
                            className='block truncate rounded-md px-2.5 py-1 text-xs text-neutral-600 hover:bg-neutral-100 hover:text-neutral-900 data-[active="true"]:bg-neutral-900 data-[active="true"]:font-medium data-[active="true"]:text-white'
                            data-active={feature === featureKey && file === fileKey && cname === name}
                          >
                            {name}
                          </Link>
                        </li>
                      ))}
                    </ul>
                  </div>
                ))}
            </section>
          ))}
        </div>
      </nav>

      <main className='flex-1 overflow-y-auto p-8'>
        {!Component ? (
          <p className='text-sm text-neutral-500'>
            {previews.length > 0 ? 'Select a preview.' : 'No feature *.preview.tsx files found.'}
          </p>
        ) : (
          <div className='mx-auto max-w-5xl'>
            <PreviewFrame
              key={`${feature}/${file}/${cname}`}
              heading={
                <h1 className='text-xl font-bold'>
                  {feature} / {file} / {cname}
                </h1>
              }
              Component={Component}
              className='bg-white p-6 shadow-xs'
            />
          </div>
        )}
      </main>
      <Toaster />
    </div>
  );
}
