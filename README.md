# leap_stay

## Development container

Install Docker with Compose, VS Code, and the Dev Containers extension. Open this repository in VS Code and select **Dev Containers: Reopen in Container**. The first build downloads the development tools and a Chromium browser. The container provides Java, Node.js, Python, Playwright, and a private PostgreSQL service. The workspace user is matched to your Linux host UID and GID to keep workspace files accessible on the host.

In a container terminal, start the backend or run its tests:

```sh
cd backend/leap-stay
./mvnw spring-boot:run
./mvnw test
```

The commands are alternatives: stop the application before running the tests. VS Code forwards application port 8080; if it is occupied on the host, change the local port in the Ports view. The database is not published to the host. Its connection settings are supplied automatically inside the container. Its password is a public, local-development-only value, not a production credential.

Run `sh .devcontainer/check.sh` from the repository root inside the container to check the shared runtimes, Docker access, and Chromium launch.

Run `sh .devcontainer/integration-test.sh` inside the container to run the backend tests and check application startup against the development database. It builds a temporary copy and requires port 8080 to be free inside the container.

Python and Playwright are available from the shared development tools environment. For project-specific dependencies, create a virtual environment and install the matching Playwright version before using its preinstalled Chromium browser. Add further tools or dependencies to the development container as the frontend and data projects evolve.

Database data persists across container restarts. To delete **all** development database data and recreate it, run this from the repository root on the host, while the development container still exists:

```sh
project=$(docker ps -a --filter "label=devcontainer.local_folder=$PWD" --filter "label=com.docker.compose.service=workspace" --format '{{.Label "com.docker.compose.project"}}')
test -n "$project" && docker compose -p "$project" -f .devcontainer/compose.yaml down --volumes
```

Reopen the development container afterwards. This command removes the Compose project's containers and named volumes.

The container uses the host Docker daemon for Testcontainers. Docker access is effectively host-root access; only open trusted repositories and run trusted code. Docker bind mounts created inside the container use host paths, not container paths. The default setup expects the standard Docker socket; rootless Docker users must configure the socket mount for their installation.

The container does not change ownership of existing workspace files. If an earlier root-run build left `backend/leap-stay/target` owned by root, fix its ownership on the host before building in the workspace: `sudo chown -R "$(id -u):$(id -g)" backend/leap-stay/target`.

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