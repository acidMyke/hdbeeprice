# AGENTS.md

Guidance for AI coding agents working in this repository. Read this before making changes.

## Project Overview

**Estimator Web Application** (`hdbeeprice`) is a monorepo containing two independently-run subprojects, plus an ML worker that ships with the backend:

| Layer                 | Path        | Stack                                                                                                                                                                  |
| --------------------- | ----------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Backend (Python)      | `./backend` | Python ≥3.15, FastAPI, SQLModel + SQLAlchemy 2.0 (sync engine), Alembic, PostgreSQL (`psycopg`), managed with `uv`, formatted/linted with `ruff`                       |
| Frontend (TypeScript) | `./web_app` | React 19, Vite via pnpm, TanStack Router (file-based) + TanStack Query + TanStack Form, Tailwind CSS v4, shadcn/ui (Base UI flavor), `orval`, `oxfmt`/`oxlint`, Vitest |

The backend owns the API contract. On startup it writes an OpenAPI spec (`backend/openapi/spec.json`), and the frontend generates its typed API client from that spec via `orval`. **Treat the backend OpenAPI spec as the single source of truth for API types.** In production the backend also serves the built SPA from `web_app/dist`; in development Vite serves the app and proxies `/api` to the backend.

**This app is designed to be developed inside the Dev Container** (`.devcontainer/`), which already provisions Python/Node toolchains and the database/mail services — see "Development Environment (devcontainer)" below.

## Development Environment (devcontainer)

Open the repository with **"Reopen in Container"** (VS Code / Dev Containers) and work from `/home/vscode/hdbeeprice` inside it. Do not replicate the toolchain on the host, and do not `docker compose up` the stack yourself — the container starts it.

| Piece        | Details                                                                                                                                                                                                                             |
| ------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Container    | `.devcontainer/Dockerfile` (`uv:python3.15-trixie`) + Node 24 / pnpm, `gh`, `jq`/`yq`, git, zsh; compose service `dev-container`, user `vscode`, workspace folder `/home/vscode/hdbeeprice`                                         |
| Services     | `postgis` (`postgis/postgis:17-3.5-alpine`, `5432`, volume `pgdata`), `mailpit` (SMTP `1025`, UI `8025`). Neither publishes a host port; to open the Mailpit UI, forward `mailpit:8025` in VS Code                                  |
| Injected env | `POSTGRES_USER=postgres`, `POSTGRES_PASSWORD` (compose default, override with the host variable), `POSTGRES_DB=localdb`, `POSTGRES_HOST=postgis`, `POSTGRES_PORT=5432`, `MAILPIT_HOST=mailpit`, `MAILPIT_PORT`, `MAILPIT_SMTP_PORT` |
| Lifecycle    | `postCreateCommand`: `zsh .devcontainer/postCreate.sh`; `postStartCommand`: `zsh .devcontainer/postStart.sh`                                                                                                                        |

- **Connect to PostgreSQL as `postgis:5432`.** Because `POSTGRES_*` and `MAILPIT_*` are injected by compose, `backend/.env` only needs the settings compose doesn't provide (see "Environment / settings").
- `postCreate.sh` is an **interactive one-time setup**: GitHub CLI web login, git `user.name`/`user.email`, an SSH commit-signing key uploaded to GitHub, `origin` → `https://github.com/acidMyke/hdbeeprice.git`, `JWT_SECRET_KEY` and `OTP_HMAC_SECRET_KEY` generated into `backend/.env` when unset, and zsh `uv`/`pnpm` wrappers that `cd` into `backend/` / `web_app/`. If it aborts, rerun it from the repo root (`zsh .devcontainer/postCreate.sh`); it is safe to re-run.
- `postCreate.sh` does **not** copy `.env.example`. Without `cp backend/.env.example backend/.env`, the defaults are production ones (`IS_PROD=True`, 8+ char passwords, admin domains restricted).
- `postStart.sh` runs `uv sync --all-extras` (backend) and `pnpm install --frozen-lockfile` (web_app) on **every** container start. Keep `pyproject.toml`/`uv.lock` and `package.json`/`pnpm-lock.yaml` in sync and committed, otherwise the container cannot install dependencies on start.
- Ports used inside the container: Vite dev server `127.0.0.1:5001` (`pnpm dev`), FastAPI `:5000`. No `forwardPorts` are declared — VS Code forwards listening ports automatically.
- Agents: run every `uv`/`pnpm`/`ruff` command **inside** the container (that is where the toolchains and services live), and prefer the container's env over hardcoding connection strings.

## Repository Layout

```
hdbeeprice/
├── AGENTS.md / README.md
├── .agents/skills/                  # agent skills (see "Available Skills")
├── .devcontainer/                   # primary dev environment (see "Development Environment")
├── .github/workflows/               # build-deploy-main.yml
├── .vscode/settings.json            # oxc + ruff + vitest wiring; generated files marked read-only
├── Dockerfile                       # `web` and `worker` production images
├── compose.yml / .env.example       # production stack (traefik, postgis, backup, alembic, webapi)
├── infra/                           # IaC (terraform, cloud-init, postgres roles, traefik)
├── data/ , tmp/                     # local datasets / object storage / scratch (gitignored or empty)
├── backend/                         # Python backend (project/distribution name: `application`)
│   ├── .env / .env.example          # settings for the `core/settings` classes (never commit .env)
│   ├── pyproject.toml               # deps, dependency groups, console scripts, ruff config
│   ├── alembic.ini , alembic/       # env.py uses app_metadata; post-write hook runs `uv run ruff format`
│   ├── openapi/
│   │   ├── spec.json(+.sha256)      # GENERATED at startup — do not hand-edit
│   │   └── external/                # vendored third-party specs (mailjet, filtered-mailjet, flyio-machines)
│   └── src/
│       ├── application/
│       │   ├── server.py            # FastAPI app, /api router wiring, SPA route registration
│       │   ├── lifespan.py          # writes OpenAPI spec + hash, runs orval, adds the model registry
│       │   ├── model_metadata.py    # imports every feature model; app_metadata + ml_target_metadata
│       │   ├── seeds.py             # registry of the seed data synced by `alembic upgrade head`
│       │   ├── scripts/             # dev.py, codegen.py, migrate_ml.py
│       │   ├── core/                # database, ml_database, models, security, mailer, storage, datafetcher (data.gov.sg / OneMap), pathings, spa, settings/*
│       │   └── features/<feature>/  # models, service, router, deps (+ paths, slim_models for worker APIs)
│       ├── ml/                      # worker process: main.py, client.py, ingest/, train/
│       ├── mailjet_send_client/     # GENERATED (openapi-python-client)
│       └── flyio_machines_client/   # GENERATED (openapi-python-client)
└── web_app/                         # TypeScript frontend
    ├── .env.example                 # VITE_API_MOCKING, VITE_INCLUDE_PREVIEW_PAGE
    ├── package.json                 # scripts: dev, build, preview, generate-routes, test, lint, fmt, check
    ├── vite.config.ts               # dev server 127.0.0.1:5001, /api proxy → :5000, msw plugin, build → dist/
    ├── .oxfmtrc.json / .oxlintrc.json
    ├── orval.config.ts              # generates src/api/generated from ../backend/openapi/spec.json
    ├── tsr.config.json              # route generation for `tsr generate`
    ├── components.json              # shadcn/ui config (base-vega, Base UI, `@` aliases)
    ├── tsconfig.json                # strict TS, `@/*` → `./src/*` path alias
    └── src/
        ├── main.tsx                 # getRouter() + RouterProvider, optional MSW startup
        ├── router.tsx               # getRouter(): router options (preload on intent, preload stale time 0) + type registration
        ├── routeTree.gen.ts         # GENERATED — do not edit
        ├── styles.css               # Tailwind v4 entry, theme tokens, fonts
        ├── routes/                  # file-based routes: _public/, admin/, preview/
        ├── api/generated/           # GENERATED by orval — do not edit
        ├── api/mocks/               # handlers.ts (shared MSW handlers), mock-api.tsx (mocks of one preview)
        ├── features/<feature>/      # feature components (auth, admin_auth forms)
        ├── components/
        │   ├── ui/                  # shadcn/ui components (CLI-generated) + *.preview.tsx
        │   ├── blocks/              # app compositions (header, footer, admin side menu, ...)
        │   └── fields/              # pre-bound TanStack Form field components
        ├── hooks/                   # form-context.ts + form.ts (useAppForm)
        └── lib/                     # utils.ts (`cn`), query.ts (shared queryClient), constants.ts (nav links)
```

## Backend — `backend`

### Setup & run

Run all commands from `backend/`.

```sh
uv sync                              # install/update deps
cp .env.example .env                 # overwrites .env: set JWT_SECRET_KEY and OTP_HMAC_SECRET_KEY (`openssl rand -hex 32`)
uv run dev                           # API on 0.0.0.0:5000 with reload (application.scripts.dev:main)
uv run alembic upgrade head          # apply app DB migrations and sync the seed data
uv run migrate-ml                    # create/sync the ML database
uv run create-dev-token <name>       # create a developer token; printed once, only its hash is stored
uv run worker <machine_id> <token>   # ML worker (ml.main:main); the API prints this command when it queues a job
uv run genschema                     # write openapi/spec.json and run orval without starting the server
uv run genpyclient                   # regenerate the Mailjet and Fly.io clients
uv run mltest                        # ad-hoc feature-preparation run (ml/scripts/test.py), not a test suite
uv run pytest                        # pytest is installed; there are no tests yet
```

- The project/distribution name is **`application`** with a src layout, so the ASGI import path is **`application.server:app`**. There is no `application` console script.
- No Python type checker is configured (VS Code uses Pylance `standard` mode).
- Startup runs `application/lifespan.py`: it serializes `app.openapi()` to `openapi/spec.json`, writes `openapi/spec.json.sha256`, and shells out to `pnpm orval` in `web_app/` when the hash changed (or `web_app/src/api/` is empty). Orval failures are only printed as `failed to generate orval client`.
- **Gotcha:** `src/api/` always contains `mocks/`, so deleting `src/api/generated/` does not trigger regeneration; run `pnpm orval`.
- `IS_PROD=False` makes `core/spa.py` redirect `/` to `/docs`; `IS_PROD=True` (the default) serves `web_app/dist` (SPA fallback) and `/assets`.

### Environment / settings

Settings are one `.env` read by several `BaseAppSettings` subclasses in `src/application/core/settings/`:

| Module          | Settings                                                                                                                                                                                                                                                                                |
| --------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `base.py`       | `IS_PROD` (default `True`), `DEBUG`, `SERVER_URL` (the worker calls back to this)                                                                                                                                                                                                       |
| `database.py`   | `POSTGRES_USER`, `POSTGRES_PASSWORD` (**required**), `POSTGRES_DB`, `POSTGRES_ML_DB`, `POSTGRES_HOST`, `POSTGRES_PORT`, `SQL_ECHO` (default `True`) → app, ML and ADBC connection strings                                                                                               |
| `security.py`   | `JWT_SECRET_KEY`, `OTP_HMAC_SECRET_KEY` (both **required**, ≥64 hex chars), `JWT_ISSUER`, `JWT_ALGORITHM`, `OTP_MAX_AGE_MINUTE`, `USER_SESSION_TOKEN_EXPIRE_DAYS`, `ADMIN_SESSION_TOKEN_EXPIRE_MINUTES`, `ADMIN_ALLOWED_EMAIL_DOMAINS`, `USER_PASSWORD_POLICY`, `ADMIN_PASSWORD_POLICY`, `WORKER_TOKEN_EXPIRE_MINUTES` |
| `email.py`      | `MAILJET_API_KEY`, `MAILJET_API_SECRET`, `FROM_EMAIL`, `FROM_NAME`, `MAILPIT_HOST`, `MAILPIT_PORT`, `MAILPIT_SMTP_PORT` (mail goes to Mailpit over SMTP while the Mailjet key/secret are unset)                                                                                         |
| `datasource.py` | data.gov.sg and OneMap base URLs, credentials, HTTP timeout/retry                                                                                                                                                                                                                       |
| `storage.py`    | `BUCKET_NAME`, `ENDPOINT_URL_S3`, `ACCESS_KEY_ID`, `SECRET_ACCESS_KEY`, `REGION` (all or none; none = local store at `LOCAL_STORAGE_PATH`, default `data/storage`)                                                                                                                      |
| `flyio.py`      | `FLY_API_HOSTNAME`, `FLY_API_TOKEN`, `FLY_MACHINES_WORKER_{NAME,REGION,IMAGE}`                                                                                                                                                                                                          |
| `stripe.py`     | `STRIPE_SECRET_KEY`, `STRIPE_WEBHOOK_SECRET`, `STRIPE_PRICE_ID` (unused so far)                                                                                                                                                                                                         |
| `worker.py`     | worker CLI arguments `MACHINE_ID`, `TOKEN`; `JOB_TIME_LIMIT_MINUTES` (default 30), after which the worker fails the running job and exits; importing it outside the worker fails                                                                                                                                                                                                       |

Add a new env var as a field on the relevant settings class **and** to `.env.example`; new variables must also be provisioned in the deployed environment.

### Lint & format

```sh
uv run ruff check .          # lint
uv run ruff check . --fix    # autofix
uv run ruff format .         # format
```

Ruff config lives in `pyproject.toml` (`src = ["src"]`, `ignore = ["EXE002"]`, generated clients excluded). Alembic runs `uv run ruff format` on every generated revision (`[post_write_hooks]` in `alembic.ini`).

### Database migrations (Alembic)

`alembic/env.py` imports `application.core.database.database_engine`, `application.core.settings.database.database_settings` and `application.model_metadata.app_metadata`. To pick up a new model in autogenerate you **must** import it in `src/application/model_metadata.py`.

```sh
uv run alembic revision --autogenerate -m "describe change"
uv run alembic upgrade head
uv run alembic downgrade -1
```

### Seed data (app DB)

Rows that are defined in code are synced at the end of every `alembic upgrade head`, in the same transaction as the migrations and also when there is no new revision.

| File                         | Role                                                                          |
| ---------------------------- | ----------------------------------------------------------------------------- |
| `core/database.py`           | `Seed` (`model`, `rows`, `key`, `prunable`, `exclude_fields`) and `sync_seed` |
| `features/<feature>/seed.py` | the rows, as a `Seed` constant                                                |
| `application/seeds.py`       | `SEEDS`, the registry: a seed that is not listed here is never synced         |

- `key` matches a row in the code with the one in the database and must be unique within the seed. Changing a key field creates a new row.
- Nothing is deleted by default: rows that were added to the database stay, and so do rows that you remove from the code.
  - `uv run alembic -x prune=true upgrade head` (`-x` goes before `upgrade`) deletes every row that is not in the code, for seeds with `prunable=True`.
  - Keep `prunable` off when other tables refer to the rows. The deploy never prunes.
- `prunable=True` deletes rows that are not in the code (`MrtStage`, `PointOfInterest`). Leave it off when other tables refer to the rows (`LookupValue`).
- **Adding a seed:** create the table with a normal revision, add a `Seed` in the feature's `seed.py` and list it in `SEEDS`.
- **Changing rows:** edit `seed.py`, then run `uv run alembic upgrade head`. No revision is needed. Never insert seed rows from a revision, it would run only once per database.

### ML database sync

Tables on `MLSQLModel` live in a separate PostGIS database (`POSTGRES_ML_DB`) and are **not** tracked by Alembic revisions, because their data can always be ingested again. After changing one of these models, run:

```sh
uv run migrate-ml   # application/scripts/migrate_ml.py → application/core/ml_database.py
```

It creates the database and the `postgis` extension when missing, then uses Alembic's autogenerate diff to find changed tables. Unchanged tables are left alone; **changed tables (and tables with a foreign key to them) are dropped and recreated empty**, so re-ingest afterwards. Tables that are not in the metadata are never touched. New ML models need `table=True` and must be imported in `src/application/model_metadata.py`.

### Architecture & conventions

- **Feature-oriented structure**: each domain lives in `src/application/features/<feature>/` with these file roles:
  - `models.py` — SQLModel tables + request/response schemas
  - `service.py` — business logic operating on a `Session`
  - `router.py` — FastAPI `APIRouter` endpoints
  - `deps.py` — FastAPI dependencies (auth, current user, ...)
  - Some features only need a subset (`users`/`admin` have `models` + `service`).
- **Router wiring happens in `application/server.py`**: a single `api_router = APIRouter(prefix="/api")` mounts each feature router with an explicit `prefix=`.
  - In the OpenAPI schema (tags drive orval grouping): `/admin/auth`, `/admin/console`, `/auth`, `/predict`, `/market`, `/subscription`, `/user`, `/landing`.
  - `include_in_schema=False`: `/health` (+ `/health/db`), `/ml-worker` (`ml_worker`, `ml_train`, `ml_data` routers), `/ml-model`, and `/stripecb`.
- **Models**: SQLModel-first. Two metadata bases in `core/models.py`: `AppSQLModel` (app DB, Alembic) and `MLSQLModel` (ML DB, `migrate-ml`). Use the shared mixins:
  - `IdMixin` → UUID primary key (`uuid4`)
  - `TimestampMixin` → `created_at` / `updated_at` (UTC)
  - `SoftDeleteMixin` → `deleted_at` (nullable, indexed)
  - Prefer soft deletes (`deleted_at == None` filters) over hard deletes.
  - `MlIdMixin` / `MlTimestampMixin` / `MlSoftDeleteMixin` are the ML database equivalents.
  - Use `TYPE_CHECKING` imports to avoid circular imports between `users`/`admin` and `auth`/`admin_auth` models.
- **Database is synchronous**: `core/database.py` uses `create_engine` + `sqlmodel.Session` and injects it via `DatabaseSession` (app DB), `MLDatabaseSession` or `MlAdbcConnectionDep` (ML DB, bulk ingest). `sqlalchemy[asyncio]`/`greenlet` are installed and `database_settings.async_connection_string` exists, but nothing uses an async engine today — do **not** introduce `AsyncSession`/async engine without coordinating, it would break Alembic and the existing services.
- **Route handlers and dependencies that use the database are plain `def`**, FastAPI then runs them in a threadpool. In an `async def` the sync session blocks the event loop, and with it every other request.
- **Background tasks** (`BackgroundTasks`, see `ml_data/importer.py` and `ml_model/loader.py`) run inside the API process, and production has 1 GB of RAM for everything:
  - Write them as plain `def`, for the same reason as the handlers.
  - Open a new `Session(database_engine)` in the task. The dependencies of the request stay open until the task ends, so do not inject `MlAdbcConnectionDep`, and do not read models after the commit in the handler.
  - Hold `heavy_work_lock` (`core/heavy_work.py`) for work that needs a lot of memory. It works within one process only: do not add uvicorn workers.
  - Stream files in batches (`pyarrow.parquet.ParquetFile.iter_batches`) instead of reading them whole.
  - Tasks are lost on a restart. Save their status in the database, and mark unfinished ones as failed in `lifespan.py` instead of starting them again.
- **Errors that a page has to handle**: raise `ApiError` (`core/api_error.py`) with an `ApiErrorCode`, and the request `field` when the user can correct one. Declare the status codes with `responses=api_error_responses(...)`, so that the generated client knows the body: `{"detail": {"code", "message", "field"}}`. Validation errors keep the body of FastAPI.
- **Pydantic schemas** (request/response bodies) live alongside the models; base "table-less" models are plain `SQLModel` classes, table models set `table=True`.
- **Security** (`core/security.py`): argon2 for password hashing, HMAC-SHA256 for OTP codes, PyJWT for ephemeral tokens and short verification flows, opaque random `secrets.token_urlsafe` session tokens stored in httpOnly, `secure`, `samesite="lax"` cookies. Do not leak secrets to logs.
- **Email** (`core/mailer.py`): sends through `src/mailjet_send_client/`, or SMTP to Mailpit when Mailjet is unconfigured. Regenerate the client (`uv run genpyclient`) instead of hand-editing it.
- **Paths** (`core/pathings.py`): the one place that resolves repo-relative locations (`openapi/spec.json`, `web_app/`, `web_app/dist/`, `data/`, `tmp/`). Use it instead of recomputing `Path(__file__).parents[...]`.
- **`src/ml/`** is the worker, a second top-level module in the same distribution. Keep it import-light: it shares only `slim_models.py`, `paths.py`, settings and a few `core` helpers with the API (no SQLModel/SQLAlchemy). Web-only dependencies live in the `webonly` uv group, which the worker image omits.
- **Developer tokens** (`features/dev/`): `DeveloperTokenDep` protects the developer endpoints with a bearer token from the `developertoken` table, which stores only the SHA-256 hash. Revoke one by setting its `deleted_at`.
- **Worker job flow**: `create_job` (`ml_worker/services.py`) queues a `WorkerJob` and, if no machine is active, creates one. Active means not retired (`suicide_at`) and with an unexpired token: a worker token stops working `WORKER_TOKEN_EXPIRE_MINUTES` (default 12) after the machine's `last_heartbeat`, and only its SHA-256 hash is stored. The worker claims jobs over `/api/ml-worker`, runs `ingest` or `train` (after `ingest` it polls `/{job_id}/data` until the API has imported the files), reports status and exits when the queue is empty. Use `logging` in `src/ml/`, not `print`: the logs of a job (last 2000 entries, `ml/job_logs.py`) are sent with its final status and saved in `WorkerJob.logs`. Never log secrets. Queue one with `POST /api/ml-worker/create_job` (`{"job_type": "ingest"}`, developer token as bearer); `configuration` is validated by the model for the job type in `JOB_CONFIGURATIONS` (`ml_worker/slim_models.py`), and `"new_machine": true` retires the active machines (`suicide_at`) and creates a new one. Manage jobs with `GET /jobs`, `GET /jobs/{job_id}` and `POST /jobs/{job_id}/cancel` on the same prefix; a cancelled job keeps its row.
- **Gotcha:** Fly.io machine creation raises `NotImplementedError`. Leave `FLY_API_TOKEN` or `FLY_MACHINES_WORKER_IMAGE` empty locally.

### Backend guardrails

These files carry an explicit "discuss with the maintainer (JJ) before changing" header — changes there may be refactored or reverted:

- `src/application/core/database.py`
- `src/application/core/security.py`

In `src/application/core/settings/` only **add** fields/classes (plus `.env.example` entries) — don't restructure the package.

## Frontend — `web_app`

### Setup & run

Run all commands from `web_app/`. The toolchain is **`pnpm`**.

```sh
pnpm install               # install deps
pnpm dev                   # vite dev server: 127.0.0.1:5001 (strictPort), proxies /api → 127.0.0.1:5000
pnpm build                 # production build → web_app/dist (gitignored)
pnpm preview               # serve the build
pnpm generate-routes       # tsr generate (the router plugin also regenerates on the fly in dev)
pnpm test / pnpm test:run  # vitest (no test files yet, so test:run exits 1)
pnpm orval                 # regenerate src/api/generated/* from the backend OpenAPI spec
```

> The dev server runs on a fixed port because the backend CORS/proxy setup expects it; `strictPort` means it fails instead of silently moving to another port. If `tsr` / `orval` report "not found in node_modules/.bin", the install is incomplete — re-run `pnpm install`. `pnpm dlx <package>` can run a binary without adding it as a dependency.

### Format & lint

Formatting and linting use the **OXC toolchain**, configured in `web_app/.oxfmtrc.json` and `web_app/.oxlintrc.json` (not Prettier/ESLint, and no longer inside `vite.config.ts`). VS Code is wired to the OXC extension via `.vscode/settings.json`.

```sh
pnpm fmt           # format (oxfmt) — rewrites files
pnpm fmt:check     # verify formatting
pnpm lint          # oxlint (type-aware, tsgolint enabled)
pnpm lint:fix      # oxlint --fix
pnpm check         # oxfmt --check && oxlint && tsc --noEmit
```

Formatting rules (`.oxfmtrc.json`): `printWidth: 120`, single quotes including JSX, `arrowParens: "avoid"`, trailing commas, sorted imports and Tailwind classes, `quoteProps: "consistent"`; ignores `dist/**` and `*.gen.ts`. `pnpm check` must pass before finishing.

### Path aliases

`tsconfig.json` defines a **single `@/*` → `./src/*`** alias, resolved by Vite through `resolve: { tsconfigPaths: true }` in `vite.config.ts`:

| Alias | Target    |
| ----- | --------- |
| `@/*` | `./src/*` |

Import app code as `@/components/ui/button`, `@/components/fields/text-field`, `@/hooks/form`, `@/lib/utils`, `@/api/...` (or relative within the same folder, e.g. `./field-errors`). shadcn's `components.json` aliases (`components` → `@/components`, `ui` → `@/components/ui`, `lib` → `@/lib`, `hooks` → `@/hooks`, `utils` → `@/lib/utils`) match, so CLI-added components already use this style.

### Architecture & conventions

- **File-based routing** (TanStack Router). Add routes as files under `src/routes/`; `src/routeTree.gen.ts` is generated — never edit it. The route token is `layout` (`layout.tsx` wraps its folder); `_`-prefixed folders are pathless groups (`_public/`, `_public/_app/`, `admin/_dash/`, `admin/_whoareyou/`). Many app pages are still `PlaceholderPage`.
- **Auth guards**: layout `beforeLoad` fetches the `me` query through the shared `queryClient` (`@/lib/query`) and `redirect`s (see `_public/_app/layout.tsx`, `admin/_dash/layout.tsx`). `__root.tsx` provides that client and the devtools.
- **Navigation links** live in `src/lib/constants.ts`.
- **Component previews**: add `*.preview.tsx` next to a `ui/`, `blocks/` or `src/features/<feature>/` component; view under `/preview/components/ui`, `/preview/components/blocks` and `/preview/features`. `/preview` links to all of them. `pnpm build` leaves out everything in `src/routes/preview/` unless `VITE_INCLUDE_PREVIEW_PAGE=true` is set in the environment or `web_app/.env` (see `vite.config.ts`); the dev server always has it.
  - A `blocks/` or feature preview that needs API data wraps itself in `<MockApi handlers={...}>` (`@/api/mocks/mock-api`), see `lookup-fields.preview.tsx`. It works with `VITE_API_MOCKING` on or off, and its handlers win over the shared ones.
  - Build the handlers with the generated `get...MockHandler` functions, not with `http.get('/api/...')`, so that they are checked against the API. For an error, throw an `HttpResponse` in the resolver.
  - Mock every request of the preview: others to `/api` fail with a 501 and log `No mock for ...`, also when the shared mocks are on.
  - Do not use `delay('infinite')`: a request that never ends blocks hot updates until a reload.
  - Do not use `MockApi` in `ui/` previews. That page shows all previews at once, so mocks for the same endpoint clash.
  - Code that imports `queryClient` from `@/lib/query` directly does not use the cache of the preview.
- **Data fetching**: TanStack Query. Follow the `router-query-integration` skill — use the generated `get...QueryOptions` helpers, prefetch with `queryClient.query({ ...options, staleTime: 'static' })` (`ensureQueryData` and `prefetchQuery` are deprecated; the skill still shows them), then consume with the generated hooks from `@/api/generated/client`.
- **API mocking**: `VITE_API_MOCKING=true` in `web_app/.env` starts MSW with `src/api/mocks/handlers.ts` (built on the generated `msw`/`faker` helpers).
- **Forms**: use the composed `useAppForm` hook — see "Forms (TanStack Form)" below. Don't call `useForm` directly in routes.
- **TypeScript is strict**: `strict`, `noUnusedLocals`, `noUnusedParameters`, `noFallthroughCasesInSwitch`, `noUncheckedSideEffectImports`, `verbatimModuleSyntax` are enabled. Type-only imports must use `import type`.
- **Styling**: Tailwind CSS v4 via `@tailwindcss/vite`; the entry is `src/styles.css` (`@import 'tailwindcss'`, `tw-animate-css`, `shadcn/tailwind.css`, Geist Mono + Manrope fonts, theme tokens). `cn` lives in `src/lib/utils.ts` and is a re-export of the `cn` package.
- **shadcn/ui**: components live in `src/components/ui/` and are CLI-generated — add new ones with the `shadcn` skill/CLI rather than hand-writing, and prefer wrapping them in `src/components/` for app-specific composition.

### Forms (TanStack Form)

The app uses a **composition layer** over TanStack Form, so routes never wire inputs by hand:

- `src/hooks/form-context.ts` — `createFormHookContexts()` (exports `fieldContext`, `formContext`, `useFieldContext`, `useFormContext`). It is a separate module on purpose: field components consume `useFieldContext` without creating an import cycle with `form.ts`.
- `src/hooks/form.ts` — `createFormHook(...)` exporting `useAppForm` (plus `withForm`, `withFieldGroup`, `useTypedAppFormContext`, `extendForm`) and re-exporting the contexts. Registered components:
  - `fieldComponents`: `TextField`, `TextareaField`, `NumberField`, `SelectField`, `CheckboxField`, `SwitchField`, `OtpField`, `RadioGroupField`, `CheckboxGroupField`, `ChipsField`, `LookupSelectField`, `LookupRadioGroupField`, `LookupCheckboxGroupField`, `LookupChipsField`
  - `formComponents`: `SubmitButton`, `FormError`
- `src/components/fields/` — the pre-bound components. Each one reads `useFieldContext<T>()`, wraps a shadcn `Field` (label, optional description, error) around an `@/components/ui` control, binds `value`/`onChange` (or `checked`/`onCheckedChange`) and `onBlur`, and renders `FieldError` once the field is touched. `field-errors.tsx` holds the shared `useFieldErrorState` (reactive through `useSelector(field.store, ...)`) and `toErrorMessages`, which normalizes string/`{ message }`/`Error` errors into what `FieldError` expects.

**Field names must be exactly the names of the request fields of the API, in `snake_case`** (`preferred_towns`, not `preferredTowns`), also when the form holds the value in another type and converts it on submit. `setApiFieldErrors` matches the errors of the API to the fields by name. This is an exception to `camelCase` for TypeScript values.

Expected field value types:

| Component                                      | Field value                                                                                                                                                         |
| ---------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `TextField`, `TextareaField`                   | `string` (empty input stays `''`)                                                                                                                                   |
| `NumberField`                                  | `number \| null` — empty/invalid input writes `null`; type the default as `null as number \| null` so the key is not inferred as `null` and dropped from `DeepKeys` |
| `OtpField`                                     | `string`                                                                                                                                                            |
| `CheckboxField`, `SwitchField`                 | `boolean`                                                                                                                                                           |
| `SelectField`                                  | the `TValue` union of the `options` (`value` of the selected option; it is generic and type-checked against the field)                                              |
| `RadioGroupField`                              | same as `SelectField`, `null` when nothing is picked                                                                                                                |
| `CheckboxGroupField`                           | array of the `options` values, `[]` when nothing is picked                                                                                                          |
| `ChipsField`                                   | `TValue[]` in the order picked; `max` limits how many can be added                                                                                                  |
| `LookupSelectField`, `LookupRadioGroupField`   | `string \| null`, the `code` of the lookup value                                                                                                                    |
| `LookupCheckboxGroupField`, `LookupChipsField` | `string[]`, the `code`s of the lookup values                                                                                                                        |

Usage (generated Zod schemas work as validators, e.g. `validators: { onChange: LoginPayload }`; see `src/features/auth/`):

```tsx
const form = useAppForm({
  defaultValues: { name: '', role: 'admin' as 'admin' | 'user' },
  onSubmit: ({ value }) => {
    /* call the generated API mutation */
  },
});

<form
  onSubmit={event => {
    event.preventDefault();
    void form.handleSubmit();
  }}
>
  <form.AppField name='name' children={field => <field.TextField label='Name' />} />
  <form.AppField
    name='role'
    children={field => <field.SelectField label='Role' options={[{ label: 'Admin', value: 'admin' }]} />}
  />
  <form.AppForm>
    <form.SubmitButton>Save</form.SubmitButton>
  </form.AppForm>
</form>;
```

Form components (e.g. `SubmitButton`) read the form context from `<form.AppForm>` — rendering `<form.SubmitButton>` outside that wrapper throws `` `formContext` only works when within a `formComponent` passed to `createFormHook` ``. `SubmitButton` renders `pendingLabel` (default `Submitting...`) and sets `disabled`/`aria-busy` while the form is submitting.

Errors from the API (`src/lib/api-error.ts` reads all the error bodies):

- Submit with `mutation.mutate({ data: value }, { onError: error => setApiFieldErrors(formApi, error) })` (`@/components/fields/form-error`), which shows an error under the field it is about.
- Render `<form.FormError error={mutation.error} />` above the `SubmitButton` for the other errors. Without it they are not shown.
- Outside of a form, for example in a toast, use `getApiErrorMessage(error)`.

Options from the backend (`/api/lookup/{category}`):

- Use `field.Lookup*Field` with a `category` instead of `options`. `withLookup` (`src/components/fields/lookup-fields.tsx`) loads the options, shows the loading and error state, and hides retired options unless the user picked them before.
- Prefetch in the route loader with `queryClient.query(lookupQueryOptions(category)).catch(noop)` (`lookupQueryOptions` from `@/hooks/lookup`, `noop` from `@tanstack/react-query`). Without the `catch` it throws, so the whole page fails instead of only the field.
- Show the label of a saved code outside of a form with `useLookupLabel(category, code)`. For other uses of the options there is `useLookupOptions`.
- New category: add it to `LookupCategory` (`features/lookup/models.py`) and its rows to `features/lookup/seed.py`, then run `uv run alembic upgrade head` and `uv run genschema`.
- Saving: call `check_lookup_codes(db, category, value, saved=...)` (`features/lookup/service.py`) in the feature's service before storing codes. It takes one code or a list, and allows a retired code that was already saved.
- New control: build it with an `options` prop, then wrap it with `withLookup`.

Adding a field component:

1. Create `src/components/fields/<name>-field.tsx` (no barrel file — import it as `@/components/fields/<name>-field`).
2. Type props as `Omit<ComponentProps<typeof Control>, 'id' | 'value' | 'onChange' | 'onBlur'>` (plus `label`/`description`), spread caller props **first** and then the bound props so the hook wiring always wins.
3. Register it under `fieldComponents` in `src/hooks/form.ts`.

### Generated code — do not edit by hand

- `src/routeTree.gen.ts` — generated by `@tanstack/router-plugin` (also marked read-only in `.vscode/settings.json`)
- `src/api/generated/**` — generated by `orval` from the backend OpenAPI spec
- `backend/src/mailjet_send_client/**`, `backend/src/flyio_machines_client/**` — generated by `uv run genpyclient`

If a generated API type or endpoint is wrong, change the backend and regenerate — do not patch the generated files.

## API Contract Workflow

The two subprojects are coupled only through the OpenAPI spec:

1. Backend startup → `application/lifespan.py` serializes `app.openapi()` to `backend/openapi/spec.json`, writes the sha256 to `backend/openapi/spec.json.sha256`, and when the hash changed (or `web_app/src/api/` is empty) runs `pnpm orval` in `web_app/`.
2. `web_app/orval.config.ts` reads `../backend/openapi/spec.json` and generates into `src/api/generated/`:
   - `client/`: React Query hooks + `fetch` client, split by tag (`useSkipToken`, suspense/set-data/invalidate helpers, custom `operationName` that prefixes the verb/tag)
   - `zod/`: Zod v4 **mini** schemas, split by tag
   - `msw/` and `faker/`: mock handlers and data
   - formatted with `oxfmt`; the `System` tag is filtered out
3. Regenerate the client after any backend API change (restart the backend, `uv run genschema`, or `pnpm orval`), then commit the updated generated files.

When adding an endpoint, use clear FastAPI `tags` and `response_model`s — orval groups output by tag and derives TypeScript types from the Pydantic schemas.

## Deployment

- `.github/workflows/build-deploy-main.yml` (push to `main`): `pnpm build`, push the `web` image to GHCR and the `worker` image to the Fly.io registry, then `docker compose up -d alembic webapi` on the VPS over SSH.
- CI runs no lint, type check or tests.
- The deploy applies Alembic migrations but does **not** run `migrate-ml`.

## Available Skills

Project-specific skills live in `.agents/skills/`. Invoke them when relevant instead of improvising:

- **`sqlmodel-orm-dbhelper`** — use for designing/modifying SQLModel models, engine/session configuration, relationships, timestamps, and indexing in `backend` (models live under `backend/src/application/features/<feature>/models.py`, with `application/model_metadata.py` as the registry). References under `.agents/skills/sqlmodel-orm-dbhelper/references/` cover relationships, engine config, performance, field types, and migrations.
- **`router-query-integration`** — use when wiring TanStack Router loaders to TanStack Query (prefetching, `queryOptions`, avoiding waterfalls) in `web_app`.
- **`shadcn`** — use for shadcn/ui work in `web_app`: adding/searching components, composing UI, and design-system/token work. Initialized via `web_app/components.json` (`style: base-vega`, `baseColor: mauve`, `iconLibrary: tabler`, aliases `@/components` / `@/lib/utils` / `@/components/ui` / `@/lib` / `@/hooks`), on the **Base UI flavor** (`@base-ui/react` + `render`, not Radix `asChild`). `cn` lives in `src/lib/utils.ts` (re-export from the `cn` package). Design preset: `b6C24NuyWY` (vega/mauve, sky theme, small radius, Geist Mono + Manrope). Components already generated in `src/components/ui/` include avatar, badge, button, card, checkbox, dialog, dropdown-menu, field, input, label, select, separator, sheet, skeleton, sonner, switch, table, tabs, textarea, tooltip, chart, input-otp — treat them as CLI output (regenerate/extend via the CLI, don't restructure). App-level composition lives in `src/components/` (e.g. `src/components/fields/` for TanStack Form fields). Rules under `.agents/skills/shadcn/rules/` cover styling, forms, composition, icons, and base-vs-radix differences.

## General Conventions

- Work inside the **Dev Container** (`.devcontainer/`): it provides the Python/Node toolchains and the PostgreSQL/Mailpit services. Don't recreate that environment on the host, and check `git status` of lock files (`uv.lock`, `pnpm-lock.yaml`) before finishing so the next container start can install.
- Keep changes scoped to the relevant subproject; don't mix backend and frontend concerns in one change unless the API contract is shifting.
- Match existing naming: Python `snake_case` (SQLModel fields, functions), TypeScript `camelCase` for values / `PascalCase` for components and types. Form fields are the exception, they use the `snake_case` names of the API (see "Forms (TanStack Form)").
- Run the relevant formatter/linter before finishing:
  - Backend: `uv run ruff check . && uv run ruff format .`
  - Frontend: `pnpm check` (format check + lint + `tsc --noEmit`)
  - Neither is clean as of 2026-12-25 (`ruff check` errors, one unformatted Python file, an unused variable in `src/api/mocks/handlers.ts`): don't add new failures.
- Regenerate and commit derived artifacts when inputs change: Alembic migrations, `backend/openapi/spec.json` (+ `.sha256`), `web_app/src/routeTree.gen.ts`, and `web_app/src/api/generated/*` to keep the code usable.
- Do not commit secrets. `backend/.env` holds real credentials; `backend/.env.example` documents the expected variables.
- Prefer ASCII/UTF-8 text; keep files free of `__pycache__`/build output (already gitignored). Note `.vscode/settings.json` is committed and configures the editor toolchain.
