# Repository Guidelines

## Project: gdzienasniadanie.pl

Map-based breakfast finder for Kraków (login, ratings, saved lists, admin-edited places). Solo, after-hours project with a hard deadline of 2027-01-10. Scope and requirements: `@context/foundation/prd.md`; stack decision, rationale and deployment plan: `@context/foundation/tech-stack.md`; infrastructure, roadmap and test plan: `infrastructure.md`, `roadmap.md`, `test-plan.md` in `context/foundation/`; scaffold log: `@context/changes/bootstrap-verification/verification.md`.

## Tripwires

- Settings are env-driven (`DJANGO_SECRET_KEY` required unless `DJANGO_DEBUG=1`; see `.env.example`, a local `.env` is auto-loaded). Never commit `.env` or `db.sqlite3`.
- All new functions carry parameter and return type hints. `uv run mypy .` (strict, django-stubs, configured in `@pyproject.toml`) must report zero errors before finishing.
- Never write to `context/archive/`. `context/` is the 10xDevs workflow state (`foundation/`, `changes/`, `archive/`).
- `.claude/skills/` and `.agents/skills/` are CLI-managed (see `.claude/.10x-cli-manifest.json`); `lessons/` is course material, not product code.
- Apps are top-level siblings of `config/` (the project package); register each in `INSTALLED_APPS`.

## Commands

Versions and dependencies: `@pyproject.toml`. Package manager is `uv`.

```bash
uv sync                          # install deps into .venv
uv run manage.py runserver       # dev server
uv run manage.py migrate         # apply migrations
uv run manage.py startapp <name> # new app
uv run manage.py test --exclude-tag e2e   # fast tests, no browser
uv run manage.py test --tag e2e           # browser tests (needs internet; once: uv run playwright install chromium,
                                          # or set E2E_BROWSER_CHANNEL=chrome to use an installed Chrome)
uv run manage.py test <app>.tests.<TestCase>.<test_name>   # single test
uv run mypy .                    # type check
```

CI (`.github/workflows/ci.yml`) runs tests, browser tests, mypy and `check --deploy` on PRs and `main`. No linter is configured.

## Architecture

- `places`: `Place`/`FoodType`/`OpeningInterval` models, `services.py` (pure open-now, distance and filter logic behind the map API `/api/places/`), seed import `import_places` (`places/data/seed.json`, from OpenStreetMap, ODbL).
- `engagement`: `Rating` (1-5, one per user per place) and `SavedPlace`; `accounts`: registration and login by username or email.
- `places`: users can edit places they submitted, and delete them while nobody else has rated or saved them; everything else is admin-only.
- `e2e`: Playwright browser tests (`BrowserTestCase`, tag `e2e`); which risks to cover is set in `context/foundation/test-plan.md`.
- Opening hours older than 90 days (or unverified) are excluded from the open-now/open-on filters.
- Deployed on Fly.io (`fly.toml`, `Dockerfile`; SQLite on a volume at `/data`, migrations run at container start). The map uses OSM tiles: keep the Referer (`SECURE_REFERRER_POLICY`) and the linked attribution.

## Deployment (Fly.io, manual)

Full runbook, secrets, operations and gotchas: `@context/changes/mvp-implementation/decisions-and-deployment.md`. Decisions and deferred findings live in the same file. Run Fly commands yourself or get explicit approval first; they create billable resources.

```bash
fly auth whoami                                  # confirm the Fly account
fly deploy --app gdzienasniadanie --remote-only --ha=false   # release (one machine only: SQLite on one volume)
fly ssh console --app gdzienasniadanie -C "uv run --no-dev manage.py import_places"       # seed (first deploy)
fly ssh console --app gdzienasniadanie -C "uv run --no-dev manage.py createsuperuser"     # admin (interactive)
fly scale count 0 --app gdzienasniadanie --yes   # take down, keeps volume and data
```

One-time setup: `fly apps create`, `fly volumes create data --region fra --size 1`, `fly secrets set DJANGO_SECRET_KEY=... [DJANGO_CONTACT_EMAIL=...]`. Region `waw` no longer exists; the app uses `fra`. Migrations run at container start (not as a release command). Verify after deploy: `/privacy/` returns 200 with `referrer-policy: strict-origin-when-cross-origin`, `/api/places/` returns places.
