# Destinations table

**Status:** Completed

## Goal

Establish database migrations and provide the initial set of destinations for the accommodation heatmap.

## Scope

### Included

- Configure PostgreSQL connectivity and versioned migrations for the backend.
- Create a destinations table with city, country, latitude, longitude, and hostelworldurl columns.
- Seed the table with the 33 destinations listed below.
- Provide a root `.env.example` for local database connection settings, ignore the root `.env`, and document configuration and migrations.

### Not included

- Destination management, search, or API endpoints.
- Accommodation data, scraping, date-specific search automation, or frontend changes.

## Expected behavior

On backend startup, migrations create the table and populate it on a fresh PostgreSQL database. Restarting the backend does not duplicate the initial destinations. City and country together identify a destination. Connection details are configurable through the root environment-file workflow, with no real credentials committed. The backend has local connection defaults, and `.env.example` provides overrides for future use. The documentation explains how to load the environment file before starting the backend.

The initial city names use standardized English spellings:

- Porto, Lisbon, Faro
- Barcelona, Valencia, Alicante, Bilbao, Madrid, Malaga
- Toulouse, Marseille, Lyon, Paris, Nantes
- Zurich, Geneva
- Milan
- Luxembourg
- Brussels
- Amsterdam
- Hamburg, Nuremberg, Munich, Berlin, Dusseldorf, Frankfurt, Stuttgart
- Bristol, London, Birmingham, Manchester
- Dublin, Cork

Countries correspond to the countries of the listed cities. The table prevents duplicate destinations within the same country. Seed each city with sourced city-center coordinates and a verified Hostelworld destination listing URL, while allowing these fields to be null for future destinations. The URL identifies the destination; date and guest search parameters are outside this feature. Future migrations, rather than edits to migrations already applied, change the schema or seed data.

## Acceptance criteria

- [x] A fresh PostgreSQL database can be initialized through versioned migrations when the backend starts.
- [x] The destinations table has exactly the five requested columns; city and country are required and together uniquely identify a destination.
- [x] The initial table contains exactly the 33 standardized cities with their corresponding countries.
- [x] Each initial destination has sourced city-center coordinates and a verified Hostelworld destination listing URL; these fields remain nullable for future destinations.
- [x] Restarting the backend against the same database leaves the initial destinations unchanged and does not duplicate them.
- [x] A root `.env.example` documents the configurable database connection settings; the root `.env` is ignored, and local setup is documented without committing real credentials.
- [x] Focused migration checks and a PostgreSQL-backed integration test pass.

## Edge cases

- A migration failure must be visible and must not silently leave the application running as though initialization succeeded.
- A city name can occur in different countries, but the same city and country cannot be inserted twice.
- Missing coordinates and Hostelworld URLs are allowed for future destinations.
- Migrations must not erase existing data when the application restarts.

## Frontend mockup

Not needed: this feature does not change a screen or user interaction.

## Test plan

- Focused test: verify the seeded cities, countries, coordinates and URLs, nullable fields, required fields, and duplicate constraint against PostgreSQL.
- Integration test: start the backend with a fresh PostgreSQL database, verify migrations and seed data, then restart against the same database and verify the data remains unchanged.

## Implementation review

- [x] Each acceptance criterion is implemented
- [x] Focused tests pass
- [x] Integration test passes
- [x] Frontend mockup is not applicable

## Notes and code references

- [Project architecture](../../data/ARCH.MD) specifies PostgreSQL and the backend data flow.
- [Backend dependencies](../../backend/leap-stay/pom.xml) include Flyway and the PostgreSQL driver.
- [Backend configuration](../../backend/leap-stay/src/main/resources/application.properties) defines configurable database settings.
- [Schema migration](../../backend/leap-stay/src/main/resources/db/migration/V1__create_destinations.sql) and [seed migration](../../backend/leap-stay/src/main/resources/db/migration/V2__seed_destinations.sql) define the initial database.
- [Application tests](../../backend/leap-stay/src/test/java/com/example/leap_stay/LeapStayApplicationTests.java) verify startup, migration validation, constraints, seed data, and restart against PostgreSQL 19.
- [Setup documentation](../../README.md) includes environment configuration and coordinate attribution.
- Example destination listing: [Hostelworld Porto](https://www.hostelworld.com/hostels/europe/portugal/porto/).
- All 33 destination links returned successful responses and identified the intended city in their page titles during review.