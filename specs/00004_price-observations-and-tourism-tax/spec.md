# Price observations and tourism tax

**Status:** Completed

## Goal

Simplify stored hostel prices to date-sensitive nightly dorm starting prices, remove the separate search table, and record tourism-tax amounts for the requested destinations.

## Scope

### Included

- Store hostel price observations in one table, including enough destination and selected-stay context to query and freshness-check them without a separate search table.
- Collect the provider's displayed “Dorms From” price for the selected dates, as a per-night EUR amount.
- Stop collecting payable-locally charge notes.
- Add a nullable tourism-tax amount to destinations. Seed Porto with EUR 3.00, Barcelona with EUR 6.60, and Lisbon with EUR 4.00; leave other destinations null.
- Use a new Flyway migration and preserve existing observations when changing the schema.

### Not included

- Applying tourism tax to hostel prices or defining a tax basis beyond the supplied amounts.
- Changing the existing destination list, search destinations, or selected stay dates.
- Frontend or API changes.

## Expected behavior

The scraper continues to search the existing selected date ranges, but records each property's date-sensitive “Dorms From” price per night rather than a three-night total. A live check of the Hostelworld Porto search page showed the displayed rates changing when the selected dates changed; the page also labels its search prices as average per night. The provider listing URL and date selection are handled in [the scraper](../../data/scraper/hostelworld.py).

Each observation contains the destination, selected dates, property, nightly EUR price, and observation timestamp. Freshness is checked from recent observations for the same destination and stay. A completed search with no dorm prices is logged and writes no new observation; any older observations remain unchanged. As there is no search row for an empty result, it is not freshness-cached and may be retried on a later run.

The database contains no separate hostel price-search table and no local-charge field. Existing observations are migrated with their destination and stay context and converted from their former three-night total to an average nightly amount. The new tourism-tax field stores only the amounts supplied above; it remains null for all other seeded destinations and is not included in hostel price calculations.

## Acceptance criteria

- [x] One hostel price-observations table is sufficient for persistence and freshness checks; the separate search table is removed.
- [x] Each property observation stores its destination, selected stay, date-sensitive “Dorms From” amount per night in EUR, property identity, and timestamp.
- [x] The scraper does not collect or store payable-locally charges.
- [x] When a destination has no eligible dorm prices, the scraper logs the result, does not replace or delete prior observations, and does not create a synthetic price observation.
- [x] Fresh observations still prevent duplicate provider access for the same destination and stay within the existing freshness window.
- [x] Existing price observations are preserved by migration with their associated destination and stay context and a per-night average derived from their former three-night total.
- [x] Destinations include a nullable tourism-tax amount; Porto, Barcelona, and Lisbon have the supplied values and all other seeded cities remain null.
- [x] Focused scraper tests and PostgreSQL-backed Flyway integration tests pass.

## Edge cases

- Empty results have no observation to freshness-cache; the scraper logs and may retry them.
- Existing observations must remain intact when a later collection returns no prices.
- Selected-date rates may differ between runs; a price must not be treated as an undated generic rate.
- Historical stored totals require conversion when migrated to nightly amounts.
- Tourism-tax amounts are not assigned an unstated per-person or per-night basis and must not be added to hostel prices.

## Frontend mockup

Not needed: this change affects database and scraper behavior only.

## Test plan

- Focused tests: verify extraction of the date-sensitive nightly dorm price, selected-date context, no local-charge collection, empty-result logging and preservation of old observations, and freshness based only on observations.
- Integration test: apply Flyway migrations to PostgreSQL; verify the single-table schema, preservation and conversion of existing observations, removed search/local-charge schema, and tourism-tax values and nulls.
- Scraper integration test: exercise the collection and persistence boundary with controlled provider responses for non-empty and empty dorm results.

## Implementation review

- [x] Each acceptance criterion is implemented
- [x] Focused tests pass
- [x] Integration test passes
- [x] Frontend matches the approved mockup, when applicable (not applicable)

## Verification evidence

- `uv run --directory data pytest -q`: 63 passed, including Chromium and PostgreSQL/Flyway integration tests.
- `uv run --directory data ruff check scraper tests`: passed.
- Backend Maven tests from a temporary build copy: 4 passed, including V3-to-V4 migration with a legacy observation.
- A live Hostelworld Porto listing response contained `lowestDormPricePerNight` for all 59 listed properties; properties without dorms had a null value. The selected-date API response supplied the nightly dorm rate used by the listing.

## Notes and code references

- [Architecture](../../docs/ARCH.MD) and [existing price-search specification](../00003_hostel-price-scraper/spec.md).
- [Destination migration](../../backend/leap-stay/src/main/resources/db/migration/V1__create_destinations.sql).
- [Current price-history migration](../../backend/leap-stay/src/main/resources/db/migration/V3__create_hostel_prices.sql).
- [Scraper domain](../../data/scraper/domain.py), [provider integration](../../data/scraper/hostelworld.py), and [persistence](../../data/scraper/storage.py).
- [Scraper tests](../../data/tests/test_hostelworld.py) and [collection integration tests](../../data/tests/test_integration.py).
- [Backend migration integration tests](../../backend/leap-stay/src/test/java/com/example/leap_stay/LeapStayApplicationTests.java).