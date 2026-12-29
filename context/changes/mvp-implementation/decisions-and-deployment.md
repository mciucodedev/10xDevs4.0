# MVP implementation: decisions log and Fly.io runbook

Internal document. Written 2026-11-17 to close the first implementation thread. It records what was decided and why, the state at hand-off, and the manual steps to deploy to Fly.io. The implementation plan it came from is `plan.md` in this folder; requirements are in `context/foundation/prd.md`.

## 1. State at hand-off

| Area | State |
|---|---|
| Code | All 12 plan tasks done (FR-001..008, 010..013; FR-009 deliberately out). 106 tests pass, `uv run mypy .` clean, `manage.py check --deploy` clean with prod env. |
| Repo | Pushed to `https://github.com/mciucodedev/10xDevs4.0` (`origin/main`). Local branch `backup/pre-rewrite` still exists and contains `lessons/` in its history: never push it, delete with `git branch -D backup/pre-rewrite`. |
| Fly.io | App `gdzienasniadanie` and 1 GB volume `data` (region `fra`) exist. Machine count is **0**: the site is intentionally down (app status shows "suspended"). The deployed code is the commit with the OSM tile-policy fix. |
| Data | 34 OpenStreetMap cafés in `places/data/seed.json`. The 34 were imported into the Fly volume during the test deploy; the volume still holds them. |
| Not done | Admin user on Fly, `DJANGO_CONTACT_EMAIL`, GitHub `FLY_API_TOKEN` secret (auto-deploy), real curated seed, PRD open questions (section 5). |

## 2. Product and technical decisions

Confirmed with the owner on 2026-11-08 (the PRD left these open):

- **Rating scale:** integer 1-5, one rating per user per place; rating again replaces the old one.
- **Cold start:** unrated places show "no ratings yet". The min-rating filter hides them unless the "Include unrated" box is ticked (`include_unrated=1`, default off).
- **Submit threshold:** a user must have rated 3 distinct places (`MIN_RATINGS_TO_SUBMIT = 3`) before adding a place.
- **Food types:** `sweet`, `vegan`, `vegetarian` only (a table, so more can be added in admin). Admin tags places; user submissions arrive untagged unless the submitter ticks types.
- **Distance:** straight-line (haversine in Python), no PostGIS. Default origin is Rynek Główny (50.0614, 19.9366); the visitor can click the map or use geolocation.
- **Sign-in:** Django username + password, email required and unique (case-insensitive); login accepts username **or** email (`accounts.backends.EmailOrUsernameBackend`).

Decided by the implementer, assumptions to revisit:

- **Stack shape:** server-rendered Django, Leaflet 1.9.4 from unpkg, vanilla JS, SQLite. All filtering in `places/services.py` (pure Python; fine at ~50 places).
- **Opening hours:** weekly intervals per weekday in `Europe/Warsaw`; `closes <= opens` means the interval runs past midnight; `closes` is exclusive.
- **90-day rule (NFR):** `hours_verified_at` older than 90 days, or never set, counts as stale. Stale places are excluded from the open-now and open-on filters, still listed otherwise, API `is_open` is `null`, and the detail page warns. Editing hours in admin refreshes the date. Submitted places have no hours, so they never match the hours filters until an admin adds hours.
- **Chosen hours filter (FR-002):** `day` (0-6) + `at` (HH:MM, no timezone) query params. A day without a time is ignored (known minor, section 4).
- **Submissions:** published immediately, must lie inside a Kraków bounding box (lat 49.9-50.2, lng 19.7-20.2), Instagram URL must be http(s).
- **Details view (FR-005):** address, weekly hours, food types, rating + count, optional Instagram, "Open in Google Maps" link by coordinates.
- **Privacy page:** discloses stored data, cookies (session + CSRF), coordinates visible in server logs, unpkg/OSM IP exposure, OSM data attribution; contact address comes from `DJANGO_CONTACT_EMAIL`.
- **No email sent** in the MVP. `MAILERS` is console in dev and dummy in prod; Django check `mail.E001` is silenced for that reason, as are HSTS subdomain/preload warnings (`security.W005`, `W021`) until a custom domain exists.

## 3. Implementation rulings and incidents

- The project was not a git repo. `git init` (branch `main`) plus `.gitignore` were added so the plan's commit steps work.
- Settings were hardened first: env-driven `SECRET_KEY`, `DEBUG`, `ALLOWED_HOSTS`, `DATABASE_PATH`; a small `.env` loader in settings (skipped when `DJANGO_SKIP_DOTENV` is set, which the settings tests use). Without `DJANGO_SECRET_KEY` and without `DJANGO_DEBUG=1`, startup raises `ImproperlyConfigured`.
- `django-stubs-ext` `monkeypatch()` runs in settings so generic admin classes (`ModelAdmin[Place]`) work at runtime under strict mypy.
- `_rating_stats(place_ids)` replaced the plan's `_rating_annotations()`; `place_rating(place)` was added for the detail view.
- **Seed data:** the plan expected 30-50 curated places. The first pass shipped 6 labelled SAMPLE entries; later 34 real cafés were pulled from OpenStreetMap via the Overpass API (central Kraków, cafés with an address and parseable hours, open by 10:00 on some day, no late-night venues; 26 of 34 got food types from OSM diet tags or name/cuisine keywords, 8 have none). Hours are as OSM records them and are stamped verified on import. Data is ODbL: attribution is on the privacy page and the map. `import_places` skips existing places unless `--update`, so re-running never wipes admin edits.
- **Independent review** (Opus; Fable was unavailable for lack of credits). Fixed: (a) migrate moved from Fly `release_command` to container start (the release machine has no volume), (b) `at` with a timezone offset returned 500, now 400, (c) privacy page inaccuracies, (d) seed re-import overwriting admin edits, (e) seed `instagram_url` now validated.
- **OSM tile usage policy** was being violated: Django's default `Referrer-Policy: same-origin` stripped the Referer on tile requests, and the attribution was not linked. Fixed with `SECURE_REFERRER_POLICY = 'strict-origin-when-cross-origin'` and a link to `https://www.openstreetmap.org/copyright` on both maps (tests in `config/tests.py`).
- **Fly region:** `waw` (Warsaw) is no longer offered; `fra` (Frankfurt) is the nearest and is set in `fly.toml`.
- Plan files lived at `context/changes/mvp-implementation/`; no change was made to `context/archive/`.

## 4. Deferred minor findings (not fixed)

- Map JS: after a failed fetch the error text can replace the later empty-state text; stale responses can overwrite newer results (no request ordering / abort).
- Choosing a day without a time silently drops the open-on filter.
- Rate/Save views are `login_required` + `require_POST`: an expired session sends the user to login, then back to a GET that returns 405.
- Login timing can reveal whether an email is registered (email path skips the dummy password hash).
- Email uniqueness is enforced only in the form, not by a DB constraint.
- Deploy workflow does not wait for CI and uses unpinned `setup-flyctl@master` and `uv:latest` (Dockerfile).
- A place with verified-but-empty hours shows "Closed now" instead of "hours unknown".

## 5. Open PRD questions still open

Threshold value (#1, assumed 3), how hours stay current (#2: today only admin edits + the 90-day rule), category set and tagging (#3), details-view scope (#4), cold-start seeding of ratings (#5), measurable privacy/legal guardrail (#6), straight-line distance acceptable (#7), abuse handling for direct publishing (#8), qps/data volume (#9), measurable success target (#10), more user stories (#11), sign-in method (#12, resolved as username/email + password).

## 6. Repository and process decisions

- `lessons/` (paid course text) is **excluded**: gitignored and purged from all commits (history was rewritten before the first push; files stay on disk).
- CLI-managed skills (`.claude/skills`, `.agents/skills`, `.claude/prompts`, `skills-lock.json`, `.10x-cli.json`) are **included** in the repo.
- Never commit `.env` or `db.sqlite3` (both ignored). A scan found no secrets in the tree or history.
- First push needed the `workflow` scope on the GitHub token (`gh auth refresh -h github.com -s workflow`), because the repo contains `.github/workflows/`.
- GitHub CLI was signed in as a different account than the repo owner, and `~/.ssh/config` pointed `github.com` at a non-existent key `~/.ssh/id_ed25519`; two keys exist (`id_ed25519_personal`, `id_ed25519_agh`). Pick the right account/key before pushing from a new machine.

## 7. Fly.io runbook (manual)

### How it is wired

- `Dockerfile` builds a `python:3.14-slim` image with `uv`, runs `collectstatic`, and starts `sh -c "manage.py migrate && exec gunicorn config.wsgi ..."` on port 8080. Migrations run at container start because Fly release machines do not mount volumes.
- `fly.toml`: app `gdzienasniadanie`, region `fra`, HTTPS forced, `auto_stop_machines = "stop"` / `auto_start_machines = true` / `min_machines_running = 0`, volume `data` mounted at `/data`, and `DATABASE_PATH=/data/db.sqlite3`.
- **One machine only** (`--ha=false`): SQLite lives on a single volume. Do not scale above 1 machine.
- Secrets (set on Fly, never in the repo): `DJANGO_SECRET_KEY` (required), `DJANGO_CONTACT_EMAIL` (recommended). Non-secret env in `fly.toml`: `DJANGO_ALLOWED_HOSTS`, `DJANGO_CSRF_TRUSTED_ORIGINS`, `DATABASE_PATH`.
- Prod hardening is automatic when `DJANGO_DEBUG` is unset: SSL redirect, secure cookies, HSTS, Referrer-Policy for OSM.

### One-time setup (already done for `gdzienasniadanie`; repeat only for a new Fly account or app)

1. Install and log in: `brew install flyctl`, then `fly auth login`; check with `fly auth whoami`.
2. Create the app: `fly apps create gdzienasniadanie` (if the name is taken, choose another and update `app`, `DJANGO_ALLOWED_HOSTS` and `DJANGO_CSRF_TRUSTED_ORIGINS` in `fly.toml`).
3. Create the volume (1 GB, same region as `primary_region`): `fly volumes create data --app gdzienasniadanie --region fra --size 1 --yes`. Check available regions with `fly platform regions`.
4. Set the secret key (a random value; do not paste it anywhere):
   `fly secrets set --app gdzienasniadanie DJANGO_SECRET_KEY="$(python3 -c 'import secrets;print(secrets.token_urlsafe(64))')"`
5. Optional but needed for the privacy page's deletion contact:
   `fly secrets set --app gdzienasniadanie DJANGO_CONTACT_EMAIL=you@example.com`

### Deploy (first time and every release)

1. Make sure the working tree is committed and checks pass: `uv run manage.py test`, `uv run mypy .`.
2. Deploy: `fly deploy --app gdzienasniadanie --remote-only --ha=false`. After a scale-to-zero this recreates the machine and re-attaches the volume; data is kept.
3. First deploy only, load places: `fly ssh console --app gdzienasniadanie -C "uv run --no-dev manage.py import_places"` (idempotent; add `--update` to overwrite existing places, which also resets their hours).
4. First deploy only, create the admin (interactive; needs a password, so run it yourself):
   `fly ssh console --app gdzienasniadanie -C "uv run --no-dev manage.py createsuperuser"`
5. Verify:
   - `curl -sI https://gdzienasniadanie.fly.dev/privacy/` returns 200 and `referrer-policy: strict-origin-when-cross-origin`.
   - `curl -s https://gdzienasniadanie.fly.dev/api/places/` returns JSON with `count` 34.
   - Open the site, check the map tiles load and the attribution links to OSM; register, rate and save a place by hand (these flows were only covered by tests, not tried on the live site).
   - If `fly secrets list` still shows a secret as Staged after a deploy, run `fly secrets deploy --app gdzienasniadanie`.

### Operations

- **Status/logs:** `fly status --app gdzienasniadanie`, `fly logs --app gdzienasniadanie`.
- **Roll back:** `fly releases --app gdzienasniadanie`, then redeploy a known-good commit (`git checkout <sha>` then deploy) or `fly deploy --image <image>` from the releases list.
- **Take down, keep data:** `fly scale count 0 --app gdzienasniadanie --yes` (destroys the machine only; volume, app and secrets stay; a stopped machine would auto-start on the next request, so scale to 0 is required). Bring back with the deploy command above.
- **Backups:** volumes have daily snapshots (5 retained): `fly volumes snapshots list <volume-id>`. To copy the database off: `fly ssh sftp get /data/db.sqlite3 ./db-backup.sqlite3 --app gdzienasniadanie`.
- **Delete everything (irreversible, removes the data):** `fly apps destroy gdzienasniadanie` (volumes go with it). Do not do this unless the data is disposable.
- **Cost note:** one shared-cpu-1x machine plus a 1 GB volume is small but not free; an idle volume still bills.

### Auto-deploy from GitHub (not yet enabled)

1. The repo is pushed to `mciucodedev/10xDevs4.0`; `.github/workflows/ci.yml` (tests, mypy, `check --deploy`) runs on pull requests and pushes to `main`; `deploy.yml` runs `fly deploy --remote-only` on pushes to `main`.
2. Create a deploy token: `fly tokens create deploy --app gdzienasniadanie` (prints once).
3. Store it as a repo secret named `FLY_API_TOKEN`: `gh secret set FLY_API_TOKEN --repo mciucodedev/10xDevs4.0` (paste the token when prompted), or Settings > Secrets and variables > Actions on github.com.
4. Before enabling, address the "deploy does not wait for CI" minor (section 4), otherwise a push to `main` deploys even if CI fails. Note the deploy workflow runs `fly deploy` without `--ha=false`; add it (or keep `fly scale count 1`) so a second machine with its own empty SQLite volume is never created.
5. Pushing workflow files needs a GitHub token with the `workflow` scope (see section 6).

### Known gotchas

- Testing the production image locally over plain HTTP gets a 301 because of the SSL redirect; send `X-Forwarded-Proto: https` with curl, and set `DJANGO_ALLOWED_HOSTS=localhost` and `DJANGO_CSRF_TRUSTED_ORIGINS=https://localhost`.
- Local `docker build` is a good pre-deploy check; it was run successfully against the image before the first deploy.
- When the machine is stopped by auto-stop, the first request wakes it, which takes a few seconds.
- Moving to a custom domain later means updating `DJANGO_ALLOWED_HOSTS` and `DJANGO_CSRF_TRUSTED_ORIGINS`, adding the cert (`fly certs add`), and revisiting the silenced HSTS checks.

## 8. Suggested next steps

1. Redeploy to Fly when ready (section 7), create the admin user, set `DJANGO_CONTACT_EMAIL`, and try register/rate/save/submit on the live site.
2. Curate the real seed (replace or extend `places/data/seed.json`; verify hours and tag food types) before sharing the site; the 90-day rule makes unverified data fall out of the hours filters.
3. Gate the deploy workflow on CI and pin tool versions, then add `FLY_API_TOKEN`.
4. Fix the deferred minors that affect real users first: the 405-after-login case and the map JS error/ordering issues.
5. Answer the PRD open questions that block the next milestone (success metric, guardrail, FR-009 later).
