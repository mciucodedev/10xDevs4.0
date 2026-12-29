---
project: "gdzienasniadanie.pl"
status: active
created: 2026-12-29
main_goal: "Submit a working MVP by 2027-01-10"
north_star: "S1: a visitor filters the map and picks a place"
top_blocker: "Time: one person, after hours"
---

# Roadmap

Written on 2026-12-29, after most of the MVP was built. Done items are reconstructed from the git history; the original build order is in the [MVP plan](../changes/mvp-implementation/plan.md). Goal, north star and blocker are proposals for the owner to confirm.

## Done

| ID | Outcome | PRD refs | Commits |
|---|---|---|---|
| F1 | Settings, models, admin and seed data are in place | FR-011, FR-012 | `9441873`, `fd4aa2c`, `8ff50b8`, `f41b59a` |
| **S1** | **A visitor filters the map and picks a place (north star)** | US-01, FR-001 to FR-005, FR-013 | `a0b7e0a`, `53387c3`, `de0141d` |
| S2 | A user registers, logs in, rates and saves places | FR-006, FR-007, FR-008 | `ddb5084`, `ee2f245`, `6cbecc1` |
| S3 | An active user adds a place | FR-010 | `bced240` |
| S4 | Outdated opening hours do not mislead anyone | NFR (90 days) | `28659e0` |
| F2 | The app can be deployed, with a privacy page and production settings | Guardrails | `aadc8f9`, `405f3b3` |
| S5 | A user corrects or removes a place they added | FR-014 | `74c1ccf` |
| F3 | CI runs, and the main risks have browser tests | Guardrails | `d87a7dd`, `01949a6` |

## Next

| ID | Outcome | Status | Needs | Risk |
|---|---|---|---|---|
| S6 | The site is public again, with an admin and a contact address | ready | Owner's Fly login and approval of costs | Flows were never tried by hand on the live site |
| S7 | Opening hours and food types of the seeded places are verified | ready | S6 | Hours fall out of the filters 90 days after import |
| S8 | Known rough edges are gone: error 405 after an expired login, a leftover map error message | ready | None | Low |
| S9 | A user marks "I'm going here today" | proposed | FR-009 decision | Nice-to-have; may see little use |

## Parked

Prices and menus, travel time by public transport, other cities, native app, approval queue. Reasons are in the PRD's Non-Goals.
