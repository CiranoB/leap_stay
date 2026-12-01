# Hostel price collection

## Setup

Install [uv](https://docs.astral.sh/uv/getting-started/installation/) and the
VS Code Python Debugger extension. From the repository root:

```sh
uv python install 3.15
uv sync --directory data --locked
```

The development container already includes the Chromium version required by
this project. If that browser is missing, install a user-owned copy:

```sh
PLAYWRIGHT_BROWSERS_PATH="$HOME/.cache/ms-playwright" uv run --directory data playwright install chromium
```

Set that same `PLAYWRIGHT_BROWSERS_PATH` when running the scraper if you use
this alternative location. Installing Linux browser system dependencies may
require an administrator outside the development container.

Start the backend once to apply its Flyway migrations, including the price
tables. The scraper does not create or alter application tables. Stop the
backend afterwards if it is not otherwise needed. See the
[database setup](../README.md#database-setup) for the normal backend command.

The script uses `DATABASE_URL` when set, otherwise the existing
`SPRING_DATASOURCE_*` environment variables. The development container supplies
the latter automatically. A database URL uses the normal PostgreSQL format,
not JDBC. Connection passwords are never logged. For a terminal invocation,
load a root `.env` first when needed; it is not loaded implicitly by Python.
The VS Code launch configuration loads it automatically when present.

## Collect

```sh
uv run --directory data python -m scraper
```

Or select **Collect hostel prices** in VS Code's Run and Debug panel. The
launch task synchronizes the locked environment before launching its Python
3.15 interpreter. The integrated terminal shows five database destinations,
offers the full list, then asks which city to check. Press Enter at the city
prompt for Porto, or enter any database city, including one not displayed.
Use `City, Country` to disambiguate a city name. The prompt's initial list
comes from the live database, not the seed file.

Each run checks Friday-to-Monday stays derived from the requested horizons.
See [date logic](scraper/domain.py) for exact calculations. For each stay,
the scraper records Hostelworld's selected-date `Dorms From` price per night
for one dorm bed in EUR. It does not collect payable-locally charges or
substitute private-room prices.

Recent observations for the same destination and stay suppress provider
requests for a rolling 24 hours. Fresh stays emit `SKIP`; skips do not refresh
timestamps. At expiry, new observations are appended alongside history. If a
search returns no dorm prices, the scraper logs the result, keeps any prior
observations unchanged, and does not cache the empty result. Concurrent
identical searches are serialized using a PostgreSQL transaction advisory
lock, held until collection completes.

Blocked, malformed, incomplete, or failed searches emit `FAILED`, stay
retryable, and cause a nonzero exit status. Other stays continue. No CAPTCHA
or access-control bypass is attempted. Provider pagination links are followed
within the same browser, with stay parameters and result counts validated.
If the site changes its response format or returns incomplete pagination,
collection fails rather than caching a misleading partial result.

The provider is checked sequentially. There is no scheduler or automatic
retry loop. Confirm that your intended usage complies with the provider's
current terms and access rules before collecting at scale.

## Data

Flyway owns the schema. The [price-history migrations](../backend/leap-stay/src/main/resources/db/migration/V3__create_hostel_prices.sql)
and [consolidation migration](../backend/leap-stay/src/main/resources/db/migration/V4__consolidate_price_observations_and_tourism_tax.sql)
leave one `hostel_price_observations` table with destination, stay, property,
nightly price, currency, and UTC observation timestamp. Existing three-night
totals are migrated to average nightly prices. Destinations also have a
nullable `tourism_tax` amount; the scraper does not apply it to hostel prices.
SQLAlchemy reflects the tables to avoid a second schema definition.

## Tests

```sh
uv run --directory data pytest -q
uv run --directory data ruff check scraper tests
```

Tests require Java 25, Docker, the development PostgreSQL database, and
Chromium. Set `DATABASE_URL` if PostgreSQL is elsewhere; the test database
user must be allowed to create schemas. Integration tests create an isolated
temporary schema, apply the actual Flyway migrations through a temporary
backend build, and drop only that schema afterwards. They never clear the
development tables. Browser tests use intercepted local fixtures and do not
contact Hostelworld. The live smoke test is a separate manual invocation of
the collection command followed by a rerun to observe skips.