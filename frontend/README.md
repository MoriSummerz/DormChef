# DormChef Frontend

The frontend is a React and TypeScript client for DormChef. It hydrates recipes, kitchen inventory, and ingredient searches from the FastAPI backend instead of shipping mock data.

## Prerequisites

- Node.js 20+
- pnpm 9+

## Commands

Run these commands from `frontend/`:

| Command              | Purpose                                        |
| -------------------- | ---------------------------------------------- |
| `pnpm install`       | Install dependencies and set up the Husky hook |
| `pnpm run dev`       | Start the Vite dev server                      |
| `pnpm run lint`      | Run ESLint                                     |
| `pnpm run typecheck` | Run the TypeScript project checks              |
| `pnpm run build`     | Produce the production bundle                  |
| `pnpm run preview`   | Serve the built bundle locally                 |

## Runtime configuration

The browser client reads its API base URL from `src/lib/config.ts`.

- Default: same-origin `/api`
- Override for local development:

```bash
VITE_API_BASE_URL=http://localhost:8000/api pnpm run dev
```

## Quality checks

Frontend quality gates run in the repository-level `CI` workflow:

1. `pnpm run format:check`
2. `pnpm run lint`
3. `pnpm run typecheck`
4. `pnpm run build`

The same workflow then brings up the full Docker Compose stack and verifies that nginx can reach the backend through `/api`.

## Docker image

`frontend/Dockerfile` builds the static bundle and serves it with nginx.

- Build stage: `node:22-alpine`, `HUSKY=0 pnpm install --frozen-lockfile`, `pnpm build`
- Runtime stage: `nginx:1.27-alpine`

`frontend/nginx.conf` serves the SPA and proxies `/api` directly to `http://backend:8000` without rewriting the request path.

## Main frontend files

```text
frontend/
├── src/
│   ├── components/   Screen and shared UI components
│   ├── lib/api.ts    Typed backend API client and payload mappers
│   ├── lib/config.ts Runtime API base URL handling
│   ├── types.ts      Frontend domain types
│   ├── App.tsx       App state and screen routing
│   └── index.css     Global styles
├── nginx.conf        Static hosting and `/api` proxy config
└── Dockerfile        Production image build
```
