# Hostel price scraper

**Status:** Completed

## Goal

Collect comparable accommodation prices, starting with Porto, and retain when
each price was last seen without repeating a recently completed search.

## Scope

### Included

- A Python 3.15 project under `data/`, managed with uv and a committed lockfile.
- Playwright searches of Hostelworld using destination URLs from the database.
- An interactive city prompt before collection, with Porto as the default and
   destinations queried from the database and selectable by city and country.
   Initially show only the first five options and ask whether to show the entire list.
- One adult booking one dorm bed for three nights at each requested horizon:
   fourteen days, two calendar months, and six calendar months from the run date.
   Move each target date to Friday on or after that date, staying Friday,
   Saturday, and Sunday nights and checking out Monday. If day fourteen is
   Tuesday, check in on day seventeen, the following Friday.
- Up to five cheapest distinct available properties per stay, ranked by the
  total advertised EUR price for the full stay, not a generic starting price.
- SQLAlchemy persistence in the existing PostgreSQL database, with schema
  changes delivered through a new backend Flyway migration.
- A VS Code Python debug launch configuration using the integrated terminal.
- Focused tests and an integration test across the collection/persistence boundary.

### Not included

- Booking accommodation, authentication, payment, or bypassing access controls.
- Private rooms, other providers, other currencies, or multiple travellers.
- A web frontend, API endpoints, scheduling, or a heatmap.

## Expected behavior

1. The developer installs the project through uv and starts the scraper from
   the command line or the VS Code launch configuration. Both use the project's
   Python 3.15 environment. Setup instructions cover dependencies and Chromium.
2. The script queries the database for destination options before asking which
   city to check. Order options by city and country, initially display at most
   the first five, and ask whether the user wants the entire list. Only display
   the full list when requested. An empty city answer chooses Porto even if
   it is not among the first five displayed options. Users may enter any
   database destination without expanding the list; ambiguous names require
   a country selection. Invalid input is explained without opening the provider
   website. Do not use a hardcoded city list.
3. Capture the run's current date in the Europe/Lisbon timezone once, then
   calculate the three target dates. Calendar-month addition clamps to the
   last valid day of the target month before weekend alignment. For each
   target, choose Friday on or after that date as arrival; a Friday target
   stays unchanged, while Saturday and Sunday targets move to the next Friday.
   Departure is the following Monday, after Friday, Saturday, and Sunday nights.
4. Before contacting Hostelworld for each stay, look for a completed identical
   search within the preceding rolling 24 hours. Identity includes provider,
   destination, the final Friday arrival and Monday departure, occupancy,
   dorm-bed selection, and currency. Different run dates or horizons that
   resolve to the same stay share the same freshness check.
5. If the search is fresh, make no provider request for that stay and log its
   destination, dates, last successful check, and skip reason. Do not advance
   its timestamp on a skip. At exactly 24 hours it is eligible again.
6. Otherwise, use Playwright to obtain date-specific availability and prices
   for the selected search. Traverse all relevant results, including pagination
   where applicable, before selecting the cheapest five distinct properties.
   Ignore sponsored placement when ranking and never substitute private prices.
7. Use the provider's full-stay total for one dorm bed, including mandatory
   charges disclosed for that offer. Preserve any disclosed payable-locally
   charges separately and make exclusions clear in terminal output. If a
   trustworthy comparable total cannot be established, report a failure rather
   than saving a guessed price or marking the search successful.
8. Save successful search metadata and its selected offers atomically using
   SQLAlchemy. Each offer records property identity, name, source URL, stay
   dates, currency, total price, and a timezone-aware UTC last-seen timestamp.
   Retain historical successful observations; a fresh search does not overwrite
   earlier observations. Log a concise result summary after persistence.
9. A confirmed no-availability response is a successful empty search and also
   activates the 24-hour skip. If fewer than five properties are available,
   save only those available. Never invent missing results.
10. Network failures, access challenges, unrecognized page structure, and
    incomplete searches are failures, not empty availability. Log the problem,
    leave the stay retryable, and continue the other stays where possible.
    Do not bypass CAPTCHA or other access restrictions. Exit unsuccessfully
    if any stay fails; completed stays remain committed.
11. Serialize overlapping runs for an identical search and recheck freshness
    before provider access so simultaneous invocations cannot bypass the skip.
    Database connection failures must stop provider access for affected searches.

The provider's undated Porto page was opened in the VS Code browser during
brainstorming. It exposes generic starting prices and defaults to two guests;
those values are not valid evidence for the requested searches. Implementation
validated date-specific availability responses, explicit full-stay dorm totals,
and matching nightly breakdowns. All three live Porto searches were persisted;
see the verification evidence below.

## Acceptance criteria

- [x] uv installs and runs the project with Python 3.15 and Playwright Chromium.
- [x] VS Code launch prompts for a database city before collection; Porto is default.
- [x] Destination options are queried from the database, ordered by city and
   country, and initially limited to five displayed options; the full list
   is displayed only on request. Any database city remains selectable.
- [x] All three horizons use one adult, a dorm bed, three nights, and EUR.
- [x] Each horizon arrives on Friday on or after its target date and departs
   Monday; Friday targets remain unchanged, and weekend targets move forward.
- [x] Calendar-month clamping occurs before Friday alignment, using the run
   timezone above, including when alignment crosses a month or year boundary.
- [x] Each successful stay contains the cheapest five distinct available properties,
      or fewer only when fewer exist, using verified full-stay prices.
- [x] Saved observations have source identity, stay details, price, currency,
      and an accurate UTC last-seen timestamp, while preserving history.
- [x] A completed identical search younger than 24 hours causes no provider
      access and emits an explicit skip log without refreshing its timestamp.
- [x] At the 24-hour boundary, a search is eligible; unrelated searches are unaffected.
- [x] Searches resolving to the same final stay share the 24-hour freshness
   check even if calculated from different run dates or horizons.
- [x] Confirmed empty results are cached; failures and incomplete results are not.
- [x] Concurrent identical runs cannot duplicate a fresh collection.
- [x] SQLAlchemy writes are atomic per stay in PostgreSQL and use Flyway-owned schema.
- [x] Failures are distinguishable from empty availability and produce a failing exit status.
- [x] Focused and PostgreSQL integration tests pass, and a live Porto run either
      persists verified results or clearly reports a provider-access blocker.

## Edge cases

- Invalid or ambiguous city input; missing destination URL; empty destination table.
- Fewer than five destination options, declining or requesting the full list,
   selecting an undisplayed city, and default Porto outside the first five options.
- Month-end dates, leap years, midnight rollover, and daylight-saving transitions.
- Friday targets, Saturday and Sunday targets, and Friday alignment crossing
   month or year boundaries; distinct targets resolving to the same weekend.
- Price ties: use stable provider property identity as the final ordering key.
- Duplicate cards, sponsored cards, pagination, missing totals, changed currency,
  unavailable dorm beds, fewer than five properties, and sold-out stays.
- Partial provider failures, access challenges, concurrent runs, transaction
  rollback, and unavailable database connections.

## Frontend mockup

Not needed: this feature adds a terminal script and debugger configuration, not
an application frontend. The prompt, result summaries, skips, and errors appear
in the integrated terminal. The external Hostelworld page is viewable in the
VS Code browser for source inspection, not a frontend delivered by this feature.

## Test plan

- Focused tests: date horizons, month-end clamping before Friday alignment,
  unchanged Friday targets, weekend targets advancing to Friday, Monday
  departures, and month/year rollover. Cover database-backed destination
  selection, first-five display ordering, optional full-list display, fewer
  than five options, selection of undisplayed cities, and default Porto.
  Test search identity using final stay dates, shared freshness for targets
  resolving to the same stay, rolling freshness boundaries, skip logging,
  ranking and deduplication, price validation, empty versus failed searches,
  and exit status.
- Browser parsing tests: serve representative provider fixtures locally and
  exercise Playwright for dated results, pagination, empty availability,
  unrecognized markup, and access challenges without relying on live inventory.
- Integration test: apply the real Flyway migrations to disposable PostgreSQL,
  run the collection entry point with controlled provider pages through
   Playwright. Assert that the prompt reflects database destinations, initially
   shows only five ordered options, and expands only on request. Verify selection
   of an undisplayed city and persisted Friday-to-Monday stay dates, prices,
   and timestamps. Repeat within 24 hours, including from a different run date
   resolving to the same stay, and assert skip logs, unchanged observations,
   and no provider requests. Verify expiry, rollback, and concurrent identical
   invocations.
- Regression test: run existing backend migration tests after adding the schema.
- Live smoke test: run Porto collection and inspect persisted rows; rerun to
  demonstrate the skip. Disclose live-site blocking separately from test results.

## Implementation review

- [x] Each acceptance criterion is implemented
- [x] Focused tests pass
- [x] Integration test passes
- [x] Frontend matches the approved mockup, when applicable (not applicable)

## Verification evidence

- Verified on 2026-12-01 using uv with Python 3.15.2 and Playwright Chromium.
- `uv sync --directory data --locked` succeeded.
- `uv run --directory data pytest -q`: 64 passed, including 13 real-browser
   and PostgreSQL integration checks. Provider fixtures intercept browser
   requests locally; the database fixture applies the real Flyway migrations
   through the backend in an isolated schema and removes that schema afterwards.
- `uv run --directory data ruff check scraper tests`: passed.
- Existing backend regression tests: 3 passed with no failures or skips.
   A temporary build copy avoided pre-existing ownership errors in `target/`.
- Development Flyway startup applied the price-history migration successfully.
- Live Porto collection saved three successful searches and fifteen offers:
   2026-12-18 to 2026-12-21, 2027-02-05 to 2027-02-08, and
   2027-06-04 to 2027-06-07. SQL queries verified five observations per stay,
   exact prices, and timezone-aware timestamps.
- An immediate live rerun logged three skips, preserving the original three
   searches, fifteen observations, and success timestamps. Provider access is
   behind the freshness gate and the browser starts lazily.
- The debugger's module invocation ran successfully using the project Python
   environment and emitted the same skips. Launch and task JSON were validated.
   Attaching through the VS Code Run and Debug UI was not automated.
- Reviewed each acceptance criterion against the linked code and tests.
   No approved behavior remains open. Live prices exclude locally payable
   charges disclosed separately in the stored text and terminal output.

## Notes and code references

- [Architecture](../../docs/ARCH.MD): Python/Playwright to PostgreSQL flow.
- [Database setup](../../README.md): connection and migration conventions.
- [Destination schema](../../backend/leap-stay/src/main/resources/db/migration/V1__create_destinations.sql).
- [Seeded provider URLs](../../backend/leap-stay/src/main/resources/db/migration/V2__seed_destinations.sql).
- [Existing migration integration tests](../../backend/leap-stay/src/test/java/com/example/leap_stay/LeapStayApplicationTests.java).
- [Development database](../../.devcontainer/compose.yaml).
- [Existing browser environment](../../.devcontainer/Dockerfile).
- [Python project and dependencies](../../data/pyproject.toml).
- [Locked dependencies](../../data/uv.lock).
- [Setup, execution, and test instructions](../../data/README.md).
- [City prompt and collection entry point](../../data/scraper/cli.py).
- [Weekend dates and ranking](../../data/scraper/domain.py).
- [Provider collection and price validation](../../data/scraper/hostelworld.py).
- [Persistence and freshness locking](../../data/scraper/storage.py).
- [Price-history migration](../../backend/leap-stay/src/main/resources/db/migration/V3__create_hostel_prices.sql).
- [VS Code launch configuration](../../.vscode/launch.json).
- [uv launch task](../../.vscode/tasks.json).
- [Date and ranking tests](../../data/tests/test_domain.py).
- [City prompt tests](../../data/tests/test_cli.py).
- [Rate parsing tests](../../data/tests/test_hostelworld.py).
- [Browser tests](../../data/tests/test_browser.py).
- [PostgreSQL integration tests](../../data/tests/test_integration.py).
- [Browser and Flyway fixtures](../../data/tests/conftest.py).