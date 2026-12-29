---
project: "gdzienasniadanie.pl"
status: active
created: 2026-12-29
---

# Infrastructure

Written after the first deployment (November 2026), to record what runs and why. It is not a record of a platform comparison: none was carried out. Commands are in the [runbook](../changes/mvp-implementation/decisions-and-deployment.md), section 7.

## Decision

Fly.io, one shared-cpu machine in Frankfurt (`fra`), with SQLite on a 1 GB volume.

- Fly.io was the default deployment target of the chosen Django starter (`tech-stack.md`), and it runs a plain Dockerfile.
- A long-running container suits Django; the app needs no background jobs or realtime features.
- SQLite is enough for about 50 places and hobby traffic, and avoids paying for and running a database server.
- `fra` is the nearest available region; Warsaw is no longer offered.

## What runs

| Part | Setup |
|---|---|
| Web | `python:3.14-slim` image, gunicorn with 2 workers, port 8080 |
| Static files | WhiteNoise, collected when the image is built |
| Database | `/data/db.sqlite3` on the volume `data` |
| Migrations | At container start, because Fly release machines do not mount volumes |
| Scaling | Stops when idle and starts on request; never more than one machine |
| CI | GitHub Actions: tests, browser tests, mypy, `check --deploy` |
| Deployment | By hand, or by the CI `deploy` job when `FLY_DEPLOY_ENABLED` is `true` |
| External services | Leaflet from unpkg, map tiles from OpenStreetMap |

## Configuration

- Secrets on Fly: `DJANGO_SECRET_KEY` (required), `DJANGO_CONTACT_EMAIL` (shown publicly on `/privacy/`).
- Secret on GitHub, only for automatic deployment: `FLY_API_TOKEN`.
- Everything else is in `fly.toml`.

## Known risks

| Risk | Consequence | Handling |
|---|---|---|
| Single machine and volume | Hardware failure takes the site down | Accepted for the MVP; daily volume snapshots, 5 kept |
| A second machine gets its own empty database | Users see different data | Always deploy with `--ha=false` |
| Failing migration at start | The site does not come up | Fix or roll back to the previous image |
| unpkg or OSM unavailable | The map does not load | Accepted for the MVP |
| Idle machine | First request takes a few seconds | Accepted for the MVP |

The machine and the volume are billed; the volume costs money even while the machine is off.

## When to revisit

Move to Postgres when the app needs more than one machine, or when writes start to queue.
