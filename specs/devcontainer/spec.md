# Development container

**Status:** Approved

## Goal

Let a developer use one VS Code development container for backend, data, and future frontend work without installing their development runtimes or PostgreSQL locally.

## Scope

### Included

- A general-purpose, extensible development container with the Java version required by the backend and the tools needed to use its Maven wrapper.
- Python and Playwright browser support for data work, and Node.js for future frontend tooling without choosing a frontend framework.
- A PostgreSQL service for local application development, with persistent data across container restarts.
- Docker access from the development container for the existing Testcontainers tests.
- A workspace user matching the host user's UID/GID so files created in the repository remain usable after leaving the container.
- Instructions for prerequisites, opening the container, extending the environment, running the application and tests, and resetting the development database.

### Not included

- Production deployment, production credentials, or changes to application behavior.
- Selecting or scaffolding a frontend framework, or implementing a data pipeline.

## Expected behavior

A developer with VS Code, the Dev Containers extension, and a working Docker installation can reopen the whole repository in the container and work in its backend, data, and frontend directories. Java, Python, Playwright browser support, and Node.js are available as a foundation for current and future tooling. Files created or edited in the workspace remain usable by the host user after the container exits. The backend can connect to the development database without editing application source or committing secrets. The existing Maven wrapper can start the application and run its tests from inside the container. The application port is available to the host.

The host Docker service is used for Testcontainers. This gives the development container access to the host Docker daemon and must be documented as a security consideration. The database is for local development only and its data persists until the developer explicitly removes it.

## Acceptance criteria

- [x] The repository opens in the development container with the Java version required by the backend and a working Maven wrapper.
- [x] Python and Playwright browser support are available for data work, and Node.js is available for future frontend tooling.
- [x] Files created or edited in the repository from the container can be modified and removed by the host user after the container exits.
- [x] The development database starts with the container and the backend starts and applies its migrations using container-provided connection settings.
- [ ] The running backend is reachable from the host through the forwarded application port.
- [x] The existing Testcontainers-based tests run successfully inside the development container using Docker.
- [ ] Development database data survives a container restart and can be reset using documented steps.
- [x] The setup instructions identify prerequisites, security considerations, run and test commands, and database reset steps without requiring committed secrets.

## Edge cases

- Docker or the VS Code Dev Containers extension is unavailable: documentation explains the prerequisites.
- A host application or database port is already in use: the setup avoids requiring a fixed host database port and documents how to address an application port conflict.
- Existing development database data has already been migrated: restarting the backend preserves data and does not reapply completed migrations.
- Host and container user IDs differ: the selected permission strategy avoids leaving the host user unable to edit workspace files.

## Frontend mockup

Not needed: this changes the development environment, not the application interface.

## Test plan

- Focused test: validate the devcontainer and service configuration, Java, Python, Playwright browser support, Node.js, connection settings, and documentation commands.
- Integration test: build and open the development container, verify workspace files remain writable by the host user after exit, start the backend against its database, verify host access and persistence across restart, and run the existing Testcontainers suite inside the container.

## Implementation review

- [ ] Each acceptance criterion is implemented
- [x] Focused tests pass
- [x] Integration test passes
- Frontend mockup: not applicable.

## Notes and code references

- [Backend build](../../backend/leap-stay/pom.xml)
- [Backend connection defaults](../../backend/leap-stay/src/main/resources/application.properties)
- [Existing database integration tests](../../backend/leap-stay/src/test/java/com/example/leap_stay/LeapStayApplicationTests.java)
- [Current setup instructions](../../README.md)
- [Project architecture](../../data/ARCH.MD)
- Workspace commands run as a user matched to the host UID/GID instead of container root.
- [Runtime smoke check](../../.devcontainer/check.sh) and [backend integration check](../../.devcontainer/integration-test.sh) passed; the backend suite ran three tests.
- Database data survived a database restart. The documented reset targets the correct volume, but was not executed because it deletes data.
- VS Code host-port forwarding is configured but has not been verified through an attached editor session.
- The pre-existing workspace build output contains root-owned files; the setup instructions explain how to repair their ownership.