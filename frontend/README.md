# DormChef — Frontend

The web client for DormChef: a dorm-friendly cooking helper that matches the
ingredients you already have against recipes so you waste less food.

Built with **React 19 + TypeScript + Vite**, using **pnpm** for package
management, **ESLint** + **Prettier** for code quality, and **Husky** +
**lint-staged** for pre-commit enforcement.

## Prerequisites

- **Node.js** 20+
- **pnpm** 9+ (`npm install -g pnpm` or [other install methods](https://pnpm.io/installation))

## Getting started

```bash
cd frontend
pnpm install
```

`pnpm install` also runs the `prepare` script, which installs the Husky
pre-commit hook into the repository's `.git/hooks` path. No extra setup
is needed — cloning + installing is enough to activate the hook.

## Common commands

All commands are run from the `frontend/` directory.

| Command             | What it does                                         |
| ------------------- | ---------------------------------------------------- |
| `pnpm dev`          | Start the Vite dev server with HMR                   |
| `pnpm build`        | Typecheck (`tsc -b`) then produce a production build |
| `pnpm preview`      | Serve the built `dist/` locally                      |
| `pnpm lint`         | Run ESLint across the project                        |
| `pnpm lint:fix`     | Run ESLint with `--fix`                              |
| `pnpm format`       | Format all files with Prettier                       |
| `pnpm format:check` | Check formatting without writing (used in CI)        |
| `pnpm typecheck`    | Run TypeScript project-references typecheck, no emit |

## Code quality

### ESLint

Flat-config ESLint 9 in `eslint.config.js`, extending:

- `@eslint/js` recommended
- `typescript-eslint` recommended
- `eslint-plugin-react-hooks`
- `eslint-plugin-react-refresh` (Vite preset)
- `eslint-config-prettier` — disables rules that would conflict with Prettier

### Prettier

Configured in `.prettierrc.json`:

- no semicolons, single quotes, trailing commas
- 100-char print width, 2-space tabs, LF line endings

Files excluded from formatting live in `.prettierignore` (`dist`,
`node_modules`, `pnpm-lock.yaml`, ...).

### Pre-commit hook (Husky + lint-staged)

Husky is installed at the repository root from the frontend's `prepare`
script so the hook works across this monorepo-style layout:

```json
"prepare": "cd .. && husky frontend/.husky"
```

The hook (`frontend/.husky/pre-commit`) runs `lint-staged`, which — per
the config in `package.json` — applies:

- `eslint --fix` + `prettier --write` on staged `.ts/.tsx/.js/.jsx`
- `prettier --write` on staged `.json/.css/.md/.html/.yml/.yaml`

If the hook doesn't trigger after a fresh clone, run `pnpm install` from
`frontend/` once to re-run `prepare`.

## Continuous integration

`.github/workflows/frontend.yml` runs on pushes and PRs that touch
`frontend/**` or `docker-compose.yml`. It runs two jobs:

1. **quality** — `format:check`, `lint`, `typecheck`, `pnpm build`.
2. **docker** — builds the production Docker image from `frontend/Dockerfile`
   (no push). Only runs if `quality` passes.

Any step failing blocks the PR.

## Deployment

The frontend ships as a static SPA served by nginx out of a single
container image. Everything you need lives in `frontend/Dockerfile`,
`frontend/nginx.conf`, and the root `docker-compose.yml`.

### Build the image directly

```bash
docker build -t dormchef-frontend:latest ./frontend
docker run --rm -p 8080:80 dormchef-frontend:latest
# → http://localhost:8080
```

### Run with Docker Compose

From the **repository root**:

```bash
docker compose up -d --build    # build + start in background
docker compose logs -f frontend # follow logs
docker compose down             # stop and remove
```

The compose file publishes the container's port 80 on host port `8080`.
Change the mapping in `docker-compose.yml` if you need a different port.

### How the image is built

`frontend/Dockerfile` is a two-stage build:

1. **build** (`node:22-alpine`) — enables corepack, installs deps with
   `pnpm install --frozen-lockfile`, runs `pnpm build`, producing `dist/`.
2. **runtime** (`nginx:1.27-alpine`) — copies `dist/` into
   `/usr/share/nginx/html` and drops in `nginx.conf`, which:
   - serves `index.html` with `try_files ... /index.html` so SPA routes
     resolve correctly on refresh / deep links,
   - sets a 7-day immutable cache header on hashed static assets,
   - forces `Cache-Control: no-cache` on `index.html` so new deploys are
     picked up immediately.

`frontend/.dockerignore` keeps `node_modules`, `dist`, `.git`, and local
env files out of the build context.

### Configuration

The image is currently pure-static: there is no runtime environment
injection. When the frontend starts talking to a real backend, thread
the API base URL through `VITE_*` variables at build time, or switch to
a small entrypoint that writes a `config.js` from env vars before nginx
starts.

## Project structure

```
frontend/
├── .husky/              # Husky pre-commit hook (installed by `prepare`)
├── public/              # Static assets served as-is by Vite
├── src/
│   ├── assets/          # Images and SVGs imported from components
│   ├── lib/             # Pure helpers (e.g. match.ts — recipe matcher)
│   ├── App.tsx          # Root component
│   ├── main.tsx         # App entry point — mounts React to #root
│   ├── App.css          # Component-level styles
│   └── index.css        # Global styles and design tokens
├── index.html           # Vite HTML entry
├── vite.config.ts       # Vite config
├── tsconfig*.json       # TS project references (app + node)
├── eslint.config.js     # Flat-config ESLint
├── .prettierrc.json     # Prettier rules
├── .prettierignore      # Files excluded from Prettier
├── API.md               # Backend REST contract (reference for integration)
└── package.json         # Scripts, deps, lint-staged config
```

## Domain overview

The core idea lives in `src/lib/match.ts`: given a list of `Ingredient`s
(with a freshness `state` like `fresh`, `use_soon`, `out`, `excluded`)
and a list of `Recipe`s, `matchRecipes()` ranks recipes by:

1. fewest missing required ingredients,
2. most `use_soon` items rescued (waste prevention),
3. shortest cooking time.

`leverageBuys()` then suggests which missing ingredients would unlock
the most blocked recipes — so "buy this one thing" is always a useful
next step.

See `API.md` for the REST contract the frontend consumes.
