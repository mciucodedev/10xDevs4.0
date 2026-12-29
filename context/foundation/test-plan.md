---
project: "gdzienasniadanie.pl"
status: active
created: 2026-12-29
---

# Test plan

Risk-based: tests protect what a user would lose, not files. Written by hand following course lesson 3.1 (the `/10x-test-plan` interview was not run), after the MVP code existed. Impact and likelihood are the author's proposal, to be confirmed by the owner.

## 1. Baseline

- 116 Django tests across `places`, `engagement`, `accounts` and `config`: model and service logic, plus HTTP tests through the Django test client.
- Before this plan nothing ran the page in a browser, so `places/static/places/map.js`, which draws the main screen, was untested.
- CI had never run on GitHub, and its settings failed 53 of the then 106 tests. Fixed on 2026-12-29.

## 2. Risk map

| ID | What goes wrong for the user | Impact | Likelihood | Source | Cheapest layer | Status |
|---|---|---|---|---|---|---|
| R1 | A visitor filters "open now + vegan" and the map shows places that do not match, or nothing at all | High | Medium | PRD US-01, FR-002, FR-003; untested JS | Browser (e2e) | Covered: `test_visitor_filters_map_and_opens_matching_place`, `test_no_match_shows_empty_state`, `test_late_response_does_not_replace_newer_results`; opening hours also in `test_open_now_excludes_verified_place_that_is_closed` |
| R2 | A user edits or deletes someone else's place, or removes other people's ratings along with their own place (abuse case) | High | Medium | PRD FR-014, Access Control | HTTP | Covered: `ManageOwnPlaceTests` |
| R3 | Outdated opening hours are presented as "open now" | High | High | PRD NFR (90 days), FR-002 | Service | Covered: `HoursFreshnessTests`, `StaleHoursTests`, `StaleDisplayTests` |
| R4 | A crafted place name runs script in other visitors' browsers (abuse case) | High | Low | FR-010 publishes immediately | HTTP | Detail page covered: `test_detail_escapes_user_supplied_name`. The map builds text with `textContent`, without a test |
| R5 | A user rates twice and skews the average | Medium | Medium | PRD FR-007 | HTTP and DB constraint | Covered: `RateViewTests`, `AggregateTests` |
| R6 | A user cannot get through add, edit and delete in the real interface | Medium | Low | PRD FR-010, FR-014 | Browser (e2e) | Covered: `test_user_adds_edits_and_deletes_place` |

## 3. Rollout

1. **CI that runs** the existing suite with working settings. Done.
2. **Browser tests** for R1 and R6. Done. Checked by breaking the food filter, the opening-hours check and the marker clearing: the R1 tests failed each time.
3. **After the MVP:** script injection through the map list (R4).

## 4. Stack

- Django `TestCase` for services, models and views. Fast, no network.
- Playwright for Python on `StaticLiveServerTestCase` for browser tests, tagged `e2e`. Python rather than TypeScript, so tests share Django's test database and the project stays free of Node.
- Browser tests load Leaflet from unpkg, so they need internet. OSM tile requests are blocked to respect the tile usage policy.
- `mypy` strict covers application and test code.

## 5. Quality gates

| Gate | When | Blocks |
|---|---|---|
| Django tests, mypy | Locally before each commit; CI on pull requests and `main` | Commit by convention; deploy job in CI |
| `check --deploy` | CI | Deploy job |
| Browser tests | CI | Deploy job |

No commit hooks: the suite takes seconds and one person works on the project.

## 6. Cookbook

- **Business rule** (hours, distance, filters): `places/tests/test_services.py`, call `search_places` with a `PlaceFilter`. Pass a fixed, timezone-aware time.
- **Access rule or form**: use the Django client with `force_login`; assert the status code and that the database did not change.
- **Browser flow**: add a test to `e2e/test_user_flows.py` on `BrowserTestCase`. Create data through the ORM, act through labels and roles, assert with `expect(...)`, which waits. Never `sleep`.
- **Prove the test**: break the rule on purpose, watch the test fail, then restore the code.

## 7. Not tested on purpose

- Django's own login, admin and password validation beyond our customisations.
- OpenStreetMap tiles, Leaflet internals and visual appearance.
- Load: the target is a hobby-scale site.
