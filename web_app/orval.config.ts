import { defineConfig, pascal } from 'orval';

export default defineConfig({
  services: {
    input: {
      target: '../backend/openapi/spec.json',
      filters: {
        mode: 'exclude',
        tags: ['System'],
      },
    },
    output: {
      clean: true,
      indexFiles: true,
      mode: 'tags-split',
      client: 'react-query',
      target: './src/api/generated/client',
      formatter: 'oxfmt',
      httpClient: 'fetch',
      schemas: {
        type: 'zod',
        path: './src/api/generated/zod',
        splitByTags: true,
      },
      mock: {
        indexMockFiles: true,
        generators: [
          {
            type: 'msw',
            path: './src/api/generated/msw',
            baseUrl: '',
          },
          {
            type: 'faker',
            path: './src/api/generated/faker',
            schemas: true,
            operationResponses: true,
          },
        ],
      },
      override: {
        query: {
          useSkipToken: true,
          useSuspenseQuery: true,
          useSetQueryData: true,
          useInvalidate: true,
          docs: { route: true },
        },
        zod: {
          variant: 'mini',
          version: 4,
        },
        fetch: {
          includeHttpResponseReturnType: false,
          forceSuccessResponse: true,
        },
        operationName(operation, route, verb) {
          const tag = operation.tags?.[0] ?? '';

          const segments = route
            .replace(/[{}]/g, '')
            .split(/[/_.-]/)
            .filter(Boolean);

          const tagSegments = tag.split(/[/_. -]/).filter(Boolean);

          const normalizedSegments = segments.map(pascal);
          const normalizedTag = tagSegments.map(pascal);

          const routeName = normalizedSegments.join('');
          const tagName = normalizedTag.join('');

          const resourceName = routeName.startsWith(tagName) ? routeName : `${tagName}${routeName}`;

          return `${verb.toLowerCase()}${resourceName}`;
        },
      },
    },
  },
});
