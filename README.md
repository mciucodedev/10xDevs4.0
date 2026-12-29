# gdzienasniadanie.pl

A map for choosing where to have breakfast in Kraków: filter by opening hours, food type and rating, and see what is closest to you.

![Map of Kraków with filters and a list of breakfast places](docs/map.jpg)

Deployed on Fly.io at <https://gdzienasniadanie.fly.dev>. The machine is sometimes switched off to save costs, and the first request after a pause takes a few seconds.

## What it does

- Combines filters: open now or at a chosen day and time, food type, minimum rating.
- Orders places by distance from a point on the map or from your location.
- Leaves places out of the opening-hours filters when their hours were last checked more than 90 days ago.
- Lets registered users rate places and keep a saved list. After rating 3 places, they can add new ones.
- Lets users edit the places they added, and delete them while nobody else has rated or saved them. Admins manage everything else.

## Try it

1. Register and log in.
2. On the map, tick **Open now** or a food type and watch the results change.
3. Open 3 places and rate each one.
4. Choose **Add a place**, click the map to set the location, and publish.
5. On the new place's page, use **Edit** and then **Delete**.

## Run it locally

Needs [uv](https://docs.astral.sh/uv/); it installs the right Python version.

```bash
uv sync
cp .env.example .env
uv run manage.py migrate
uv run manage.py import_places
uv run manage.py runserver
```

Then open <http://localhost:8000>. For the admin panel at `/admin/`, first run `uv run manage.py createsuperuser`.

## Tests

```bash
uv run manage.py test --exclude-tag e2e    # fast tests
uv run playwright install chromium         # once, for browser tests
uv run manage.py test --tag e2e            # browser tests
uv run mypy .                              # type check
```

GitHub Actions runs all of them on pull requests and on `main`.

## How it is built

Django with server-rendered pages, SQLite, and Leaflet for the map. Filtering, opening hours and distance live in [places/services.py](places/services.py).

Project documents:

- [Product requirements](context/foundation/prd.md)
- [Tech stack](context/foundation/tech-stack.md)
- [Infrastructure](context/foundation/infrastructure.md)
- [Roadmap](context/foundation/roadmap.md)
- [Test plan](context/foundation/test-plan.md)
- [Implementation plans and decisions](context/changes/)

## Data

Initial places come from [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors, under the ODbL. Opening hours are as recorded there and may be wrong.
