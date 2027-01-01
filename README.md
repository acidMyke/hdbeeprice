# HDBee Price

A monorepo for the fullstack application HDBee Price with a FastAPI backend and a React SPA frontend.
The backend owns the API contract; the frontend generates its typed client from the backend's OpenAPI spec.

| Layer   | Path        | Stack                                                                  |
| ------- | ----------- | ---------------------------------------------------------------------- |
| API     | `./backend` | Python 3.15 · FastAPI · SQLModel/SQLAlchemy 2.0 · Alembic              |
| Web app | `./web_app` | React 19 · Vite · TanStack Router/Query/Form · Tailwind v4 · shadcn/ui |

Toolchain:

- backend uses `uv` + `ruff`
- the web app uses `pnpm` + `oxlint`/`oxfmt`

In production the backend also serves the built SPA from `web_app/dist`  
In development Vite serves the app on `:5001` and proxies `/api` to the backend on `:5000`

A separate ML worker (`backend/src/ml`) ingests data and trains models, taking jobs from the backend

## Getting started (Dev Container)

Development happens inside the Dev Container, which provides the Python/Node toolchains plus PostgreSQL (PostGIS) and Mailpit. Don't install the toolchain on your host.

Make sure VScode & Docker is installed

1. Open the repo in VS Code → **Reopen in Container**.
2. `postCreate.sh` runs once (interactive): GitHub CLI login, git identity + signing key, JWT and OTP secrets.
3. `postStart.sh` runs on every start: `uv sync --all-extras` + `pnpm install --frozen-lockfile`.
4. Create your `.env` from the example, then add the two secrets and set up the databases:

```sh
cd backend
cp .env.example .env          # replaces the .env made in step 2, including its secrets
openssl rand -hex 32          # paste into JWT_SECRET_KEY
openssl rand -hex 32          # paste into OTP_HMAC_SECRET_KEY
uv run alembic upgrade head
uv run migrate-ml
```

Without the example values the backend runs with production defaults.

### Run the backend

```sh
cd backend
uv run dev
```

Backend: <http://127.0.0.1:5000> (in dev, `/` redirects to `/docs`). Connect to Postgres
at `postgis:5432` from inside the container. Emails such as OTP codes go to Mailpit
(forward `mailpit:8025` in VS Code to open it).

### Run the web app

```sh
cd web_app
pnpm dev        # http://127.0.0.1:5001
```

The pages need the backend. To work on a component without it, use its preview at <http://127.0.0.1:5001/preview>.

### Run the ML worker

With the backend running, queue a job with `POST /api/ml-worker/create_job` (`{"job_type": "ingest"}` or `"train"`), sending a developer token (`uv run create-dev-token <name>`) as a bearer token. If no worker is registered yet, or with `"new_machine": true`, the backend log prints the command to run
(`GET /api/ml-worker/jobs` lists the jobs):

```sh
cd backend
uv run worker <machine_id> <token>
```

## Cheat sheet

| Task              | Backend                                       | Web app         |
| ----------------- | --------------------------------------------- | --------------- |
| Install deps      | `uv sync`                                     | `pnpm install`  |
| Dev server        | `uv run dev`                                  | `pnpm dev`      |
| Lint              | `uv run ruff check .`                         | `pnpm lint`     |
| Format            | `uv run ruff format .`                        | `pnpm fmt`      |
| Full check        | `uv run ruff check . && uv run ruff format .` | `pnpm check`    |
| Tests (none yet)  | `uv run pytest`                               | `pnpm test:run` |
| Build             | —                                             | `pnpm build`    |
| Regenerate client | `uv run genschema` (or restart)               | `pnpm orval`    |

## Database migrations (Alembic)

Autogenerate only sees models that are imported in [`backend/src/application/model_metadata.py`](/backend/src/application/model_metadata.py)
(the `app_metadata` registry), please add the imports of new feature there.

```sh
cd backend
uv run alembic revision --autogenerate -m "describe change"   # create a revision
uv run alembic upgrade head                                   # apply pending revisions
uv run alembic downgrade -1                                   # roll back the last one
```

Autogenerate diffs against the `local` database, so the `postgis` service must be up

Make sure upgrade and downgrade works first before raising pull request

Models on `MLSQLModel` (the ML database) have no revisions. Run `uv run migrate-ml` after changing them:
changed tables are dropped and recreated **empty**, so ingest their data again afterwards

## Seed data

Every `uv run alembic upgrade head` syncs them, even when there is no new revision.

To change the data, edit the `seed.py` of the feature and run the upgrade again, no revision needed:

```sh
cd backend
uv run alembic upgrade head
```

The sync only inserts and updates the rows that are in the code. Your manual edits to those rows are overwritten, but rows that
you added yourself are kept. Removing a row from the code does not delete it from the database.

To also delete seed data that are not in the code, including those manually added:

```sh
uv run alembic -x prune=true upgrade head   # -x goes before upgrade
```

To seed another table, add a `Seed` to the feature's `seed.py` and list it in [`backend/src/application/seeds.py`](/backend/src/application/seeds.py).

## How the layers couple

1. Backend startup writes `backend/openapi/spec.json` (+ `.sha256`)
2. If the hash changed, it runs `pnpm orval` in `web_app/` directory
3. `orval` generates a typed Tanstack React Query + `fetch` client, Zod schemas and MSW mocks into `web_app/src/api/generated/`

Change the backend schema to change the frontend types — never hand-edit generated code
(`web_app/src/api/generated/*`, `web_app/src/routeTree.gen.ts`, `backend/openapi/spec.json`).

## Layout

```
backend/
├── alembic/versions/        # migrations
├── openapi/spec.json        # GENERATED
└── src/
    ├── application/
    │   ├── core/            # db, security, mailer, storage, settings, paths
    │   └── features/<x>/    # models · service · router · deps
    ├── ml/                  # ML worker: ingest + train
    └── *_client/            # GENERATED Mailjet and Fly.io clients

web_app/src/
├── routes/                  # file-based TanStack Router routes
├── api/generated/           # GENERATED orval client
├── api/mocks/               # MockApi, API mocks for previews
├── features/                # feature components
├── components/{ui,blocks,fields}/  # shadcn/ui, app blocks, TanStack Form fields
└── hooks/                   # useAppForm composition
```

## Conventions in one breath

- Feature folders under `features/<feature>/`, routers wired centrally in `application/server.py`
- SQLModel-first models with shared `IdMixin` / `TimestampMixin` / `SoftDeleteMixin`; prefer soft delete
- Sync DB sessions only — don't introduce an async engine
- Frontend imports use the **`@/*` alias** (`@/components/ui/...`, `@/hooks/form`)
- Forms go through `useAppForm` (`@/hooks/form`); data fetching uses TanStack Query with `queryOptions` prefetched in route loaders

## Deployment

Pushing to `main` builds the `web` and `worker` images ([`Dockerfile`](/Dockerfile)) and deploys the web app
to the VPS with [`compose.yml`](/compose.yml). Migrations run as part of the deploy; `migrate-ml` does not.
CI runs no lint or tests, so run them before raising a pull request. Server setup lives in [`infra/`](/infra).
