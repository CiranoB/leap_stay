# leap_stay

## Database setup

The backend uses PostgreSQL and applies Flyway migrations automatically on startup. Create an empty database named `leap_stay` in a running PostgreSQL server and give your database user access to it. Java 25 and a JDK are required to build the backend.

From the repository root, copy `.env.example` to `.env` and set the connection values for your PostgreSQL server. The example uses localhost and the standard PostgreSQL port; the password is intentionally empty. The root `.env` is ignored by Git. Load it before starting the application:

```sh
set -a
. ./.env
set +a
cd backend/leap-stay
./mvnw spring-boot:run
```

Without environment overrides, the backend uses the connection defaults in `application.properties`. Use new versioned files under `backend/leap-stay/src/main/resources/db/migration` for subsequent database changes; do not edit migrations that have already been applied.

The initial city coordinates come from [GeoNames](https://www.geonames.org/) via the [Open-Meteo Geocoding API](https://open-meteo.com/en/docs/geocoding-api). Hostelworld links are destination listing pages; search dates and guest parameters are not included.

## Tests

With a Java 25 JDK and Docker running, execute `./mvnw test` from `backend/leap-stay`. The tests start a disposable PostgreSQL container.