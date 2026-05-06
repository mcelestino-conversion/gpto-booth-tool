# Workspace

## Overview

pnpm workspace monorepo using TypeScript. Each package manages its own dependencies.

## Stack

- **Monorepo tool**: pnpm workspaces
- **Node.js version**: 24
- **Package manager**: pnpm
- **TypeScript version**: 5.9
- **API framework**: Express 5
- **Database**: PostgreSQL + Drizzle ORM
- **Validation**: Zod (`zod/v4`), `drizzle-zod`
- **API codegen**: Orval (from OpenAPI spec)
- **Build**: esbuild (CJS bundle)

## Key Commands

- `pnpm run typecheck` — full typecheck across all packages
- `pnpm run build` — typecheck + build all packages
- `pnpm --filter @workspace/api-spec run codegen` — regenerate API hooks and Zod schemas from OpenAPI spec
- `pnpm --filter @workspace/db run push` — push DB schema changes (dev only)
- `pnpm --filter @workspace/api-server run dev` — run API server locally

See the `pnpm-workspace` skill for workspace structure, TypeScript setup, and package details.

## Flask Web App (root-level, "Booth Tool")

A single-file Flask application at the workspace root, matching the existing booth tool codebase structure.

### Stack
- **Framework**: Flask 3
- **ORM**: Flask-SQLAlchemy + Flask-Migrate
- **Database**: PostgreSQL (shared Replit DB, `DATABASE_URL` secret)
- **Server**: Gunicorn (autoscale-ready)
- **Python**: 3.11

### Structure
```
/
├── app.py                # Single-file Flask app — all routes
├── models.py             # SQLAlchemy models
├── prompt_runner.py      # LLM chain logic (load/run prompt files)
├── prompts/              # Prompt text files
│   ├── 01_appraisal.txt
│   ├── 02_proposal.txt
│   ├── 03_deck.txt
│   ├── 04_teaser.txt
│   └── 05_snapshot.txt
├── templates/            # Jinja2 HTML templates
│   ├── index.html
│   └── 403.html
├── static/               # CSS, JS, assets
│   ├── css/main.css
│   └── js/main.js
├── migrations/           # Flask-Migrate DB migrations
├── requirements.txt
└── gunicorn.conf.py      # Gunicorn config (reads PORT, WEB_CONCURRENCY)
```

### Running
- **Workflow**: "Flask App" — runs `gunicorn -c gunicorn.conf.py app:app` on port 8000
- **Dev**: `python app.py`
- **Migrations**: `flask db migrate -m "Description"` then `flask db upgrade`

### Environment Variables
- `DATABASE_URL` — PostgreSQL connection string (auto-set by Replit)
- `SESSION_SECRET` — Flask secret key (set in Replit secrets)
- `PORT` — Port to bind (default 8000)
- `WEB_CONCURRENCY` — Gunicorn worker count (default 4)
- `FLASK_ENV` — Set to `development` for debug mode
