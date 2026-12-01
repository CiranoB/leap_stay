package com.example.leap_stay;

import java.math.BigDecimal;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.UUID;
import java.util.stream.Collectors;

import org.junit.jupiter.api.Test;
import org.springframework.boot.WebApplicationType;
import org.springframework.boot.builder.SpringApplicationBuilder;
import org.springframework.context.ConfigurableApplicationContext;
import org.springframework.dao.DataIntegrityViolationException;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.jdbc.datasource.DriverManagerDataSource;
import org.flywaydb.core.Flyway;
import org.flywaydb.core.api.MigrationVersion;
import org.testcontainers.junit.jupiter.Container;
import org.testcontainers.junit.jupiter.Testcontainers;
import org.testcontainers.postgresql.PostgreSQLContainer;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

@Testcontainers
class LeapStayApplicationTests {

	@Container
	static final PostgreSQLContainer postgres = new PostgreSQLContainer("postgres:19-alpine");

	private ConfigurableApplicationContext startApplication() {
		return new SpringApplicationBuilder(LeapStayApplication.class)
				.web(WebApplicationType.NONE)
				.run(
						"--spring.datasource.url=" + postgres.getJdbcUrl(),
						"--spring.datasource.username=" + postgres.getUsername(),
						"--spring.datasource.password=" + postgres.getPassword());
	}

	@Test
	void migrationsSeedDestinationsAndPreserveThemOnRestart() {
		List<Map<String, Object>> firstStart;
		try (ConfigurableApplicationContext context = startApplication()) {
			JdbcTemplate jdbc = context.getBean(JdbcTemplate.class);
			firstStart = jdbc.queryForList("SELECT * FROM destinations ORDER BY country, city");
			Set<String> cities = firstStart.stream()
					.map(row -> row.get("city") + ", " + row.get("country"))
					.collect(Collectors.toSet());
			assertThat(cities).containsExactlyInAnyOrder(
					"Porto, Portugal", "Lisbon, Portugal", "Faro, Portugal",
					"Barcelona, Spain", "Valencia, Spain", "Alicante, Spain", "Bilbao, Spain", "Madrid, Spain", "Malaga, Spain",
					"Toulouse, France", "Marseille, France", "Lyon, France", "Paris, France", "Nantes, France",
					"Zurich, Switzerland", "Geneva, Switzerland", "Milan, Italy", "Luxembourg, Luxembourg",
					"Brussels, Belgium", "Amsterdam, Netherlands", "Hamburg, Germany", "Nuremberg, Germany",
					"Munich, Germany", "Berlin, Germany", "Dusseldorf, Germany", "Frankfurt, Germany", "Stuttgart, Germany",
					"Bristol, United Kingdom", "London, United Kingdom", "Birmingham, United Kingdom", "Manchester, United Kingdom",
					"Dublin, Ireland", "Cork, Ireland");
			assertThat(firstStart).hasSize(33).allSatisfy(row -> {
				assertThat(row.get("latitude")).isInstanceOf(BigDecimal.class);
				assertThat(row.get("longitude")).isInstanceOf(BigDecimal.class);
				assertThat(row.get("hostelworldurl")).asString().startsWith("https://www.hostelworld.com/hostels/europe/");
			});
			assertThat(jdbc.queryForList("SELECT column_name FROM information_schema.columns WHERE table_schema = current_schema() AND table_name = 'destinations' ORDER BY ordinal_position", String.class))
					.containsExactly("city", "country", "latitude", "longitude", "hostelworldurl", "tourism_tax");
			assertThat(jdbc.queryForMap("SELECT latitude, longitude, hostelworldurl, tourism_tax FROM destinations WHERE city = 'Luxembourg' AND country = 'Luxembourg'"))
					.containsEntry("latitude", new BigDecimal("49.60982"))
					.containsEntry("longitude", new BigDecimal("6.13268"))
					.containsEntry("hostelworldurl", "https://www.hostelworld.com/hostels/europe/luxembourg/luxembourg-city/")
					.containsEntry("tourism_tax", null);
			assertThat(jdbc.queryForObject("SELECT tourism_tax FROM destinations WHERE city = 'Porto' AND country = 'Portugal'", BigDecimal.class))
					.isEqualByComparingTo("3.00");
			assertThat(jdbc.queryForObject("SELECT tourism_tax FROM destinations WHERE city = 'Barcelona' AND country = 'Spain'", BigDecimal.class))
					.isEqualByComparingTo("6.60");
			assertThat(jdbc.queryForObject("SELECT tourism_tax FROM destinations WHERE city = 'Lisbon' AND country = 'Portugal'", BigDecimal.class))
					.isEqualByComparingTo("4.00");
		}
		try (ConfigurableApplicationContext context = startApplication()) {
			JdbcTemplate jdbc = context.getBean(JdbcTemplate.class);
			assertThat(jdbc.queryForList("SELECT * FROM destinations ORDER BY country, city")).isEqualTo(firstStart);
			assertThat(jdbc.queryForObject("SELECT count(*) FROM flyway_schema_history WHERE success", Integer.class)).isEqualTo(4);
			assertThat(jdbc.queryForObject("SELECT count(*) FROM information_schema.tables WHERE table_schema = current_schema() AND table_name = 'hostel_price_searches'", Integer.class)).isZero();
			assertThat(jdbc.queryForObject("SELECT count(*) FROM hostel_price_observations", Integer.class)).isZero();
		}
	}

	@Test
	void migrationPreservesLegacyObservationsAndConvertsTotalsToNightlyPrices() {
		String schema = "legacy_prices_" + UUID.randomUUID().toString().replace("-", "");
		DriverManagerDataSource adminDataSource = new DriverManagerDataSource(
				postgres.getJdbcUrl(), postgres.getUsername(), postgres.getPassword());
		JdbcTemplate admin = new JdbcTemplate(adminDataSource);
		admin.execute("CREATE SCHEMA " + schema);
		String separator = postgres.getJdbcUrl().contains("?") ? "&" : "?";
		String schemaUrl = postgres.getJdbcUrl() + separator + "currentSchema=" + schema;
		DriverManagerDataSource schemaDataSource = new DriverManagerDataSource(
				schemaUrl, postgres.getUsername(), postgres.getPassword());
		JdbcTemplate jdbc = new JdbcTemplate(schemaDataSource);
		try {
			Flyway.configure()
					.dataSource(schemaDataSource)
					.schemas(schema)
					.defaultSchema(schema)
					.target(MigrationVersion.fromVersion("3"))
					.load()
					.migrate();
			jdbc.update("""
					INSERT INTO hostel_price_searches
						(city, country, provider, arrival, departure, guests, accommodation, currency, checked_at)
					VALUES ('Porto', 'Portugal', 'hostelworld', '2026-12-18', '2026-12-21', 1, 'dorm', 'EUR', '2026-12-01 12:00:00+00')
					""");
			Long searchId = jdbc.queryForObject(
					"SELECT id FROM hostel_price_searches WHERE city = 'Porto'", Long.class);
			jdbc.update("""
					INSERT INTO hostel_price_observations
						(search_id, property_id, property_name, source_url, total_price, local_charges, last_seen_at)
					VALUES (?, '279606', 'The Passenger Hostel', 'https://example.test/hostel', 30.00, 'Taxes not included', '2026-12-01 12:00:00+00')
					""", searchId);
			Flyway.configure()
					.dataSource(schemaDataSource)
					.schemas(schema)
					.defaultSchema(schema)
					.load()
					.migrate();

			Map<String, Object> observation = jdbc.queryForMap("SELECT * FROM hostel_price_observations");
			assertThat(observation)
					.containsEntry("city", "Porto")
					.containsEntry("country", "Portugal")
					.containsEntry("arrival", java.sql.Date.valueOf("2026-12-18"))
					.containsEntry("departure", java.sql.Date.valueOf("2026-12-21"))
					.containsEntry("property_name", "The Passenger Hostel")
					.containsEntry("price_per_night", new BigDecimal("10.00"))
					.containsKey("observed_at");
			assertThat(jdbc.queryForObject(
					"SELECT count(*) FROM information_schema.tables WHERE table_schema = current_schema() AND table_name = 'hostel_price_searches'",
					Integer.class)).isZero();
			assertThat(jdbc.queryForObject(
					"SELECT count(*) FROM information_schema.columns WHERE table_schema = current_schema() AND table_name = 'hostel_price_observations' AND column_name = 'local_charges'",
					Integer.class)).isZero();
		} finally {
			admin.execute("DROP SCHEMA " + schema + " CASCADE");
		}
	}

	@Test
	void destinationsEnforceRequiredFieldsAndAllowOptionalFields() {
		try (ConfigurableApplicationContext context = startApplication()) {
			JdbcTemplate jdbc = context.getBean(JdbcTemplate.class);
			assertThatThrownBy(() -> jdbc.update("INSERT INTO destinations (city, country) VALUES (?, ?)", "Porto", "Portugal"))
					.isInstanceOf(DataIntegrityViolationException.class);
			assertThatThrownBy(() -> jdbc.update("INSERT INTO destinations (city, country) VALUES (?, ?)", null, "Portugal"))
					.isInstanceOf(DataIntegrityViolationException.class);
			assertThatThrownBy(() -> jdbc.update("INSERT INTO destinations (city, country) VALUES (?, ?)", "Example", null))
					.isInstanceOf(DataIntegrityViolationException.class);
			assertThatThrownBy(() -> jdbc.update("INSERT INTO destinations (city, country, latitude) VALUES (?, ?, ?)", "Example", "Portugal", 91))
					.isInstanceOf(DataIntegrityViolationException.class);
			try {
				assertThat(jdbc.update("INSERT INTO destinations (city, country) VALUES (?, ?)", "Porto", "Example country")).isEqualTo(1);
				assertThat(jdbc.queryForMap("SELECT latitude, longitude, hostelworldurl FROM destinations WHERE city = ? AND country = ?", "Porto", "Example country"))
						.containsEntry("latitude", null).containsEntry("longitude", null).containsEntry("hostelworldurl", null);
			} finally {
				jdbc.update("DELETE FROM destinations WHERE city = ? AND country = ?", "Porto", "Example country");
			}
		}
	}

	@Test
	void applicationFailsWhenMigrationValidationFails() {
		try (ConfigurableApplicationContext ignored = startApplication()) {
			assertThat(ignored.isActive()).isTrue();
		}
		JdbcTemplate jdbc = new JdbcTemplate(new DriverManagerDataSource(postgres.getJdbcUrl(), postgres.getUsername(), postgres.getPassword()));
		Integer originalChecksum = jdbc.queryForObject("SELECT checksum FROM flyway_schema_history WHERE version = '1'", Integer.class);
		try {
			jdbc.update("UPDATE flyway_schema_history SET checksum = ? WHERE version = '1'", 0);
			assertThatThrownBy(() -> {
				try (ConfigurableApplicationContext ignored = startApplication()) {
					assertThat(ignored.isActive()).isTrue();
				}
			}).hasStackTraceContaining("Migration checksum mismatch");
		} finally {
			jdbc.update("UPDATE flyway_schema_history SET checksum = ? WHERE version = '1'", originalChecksum);
		}
	}

}
