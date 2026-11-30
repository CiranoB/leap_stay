package com.example.leap_stay;

import java.math.BigDecimal;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.stream.Collectors;

import org.junit.jupiter.api.Test;
import org.springframework.boot.WebApplicationType;
import org.springframework.boot.builder.SpringApplicationBuilder;
import org.springframework.context.ConfigurableApplicationContext;
import org.springframework.dao.DataIntegrityViolationException;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.jdbc.datasource.DriverManagerDataSource;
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
					.containsExactly("city", "country", "latitude", "longitude", "hostelworldurl");
			assertThat(jdbc.queryForMap("SELECT latitude, longitude, hostelworldurl FROM destinations WHERE city = 'Luxembourg' AND country = 'Luxembourg'"))
					.containsEntry("latitude", new BigDecimal("49.60982"))
					.containsEntry("longitude", new BigDecimal("6.13268"))
					.containsEntry("hostelworldurl", "https://www.hostelworld.com/hostels/europe/luxembourg/luxembourg-city/");
		}
		try (ConfigurableApplicationContext context = startApplication()) {
			JdbcTemplate jdbc = context.getBean(JdbcTemplate.class);
			assertThat(jdbc.queryForList("SELECT * FROM destinations ORDER BY country, city")).isEqualTo(firstStart);
			assertThat(jdbc.queryForObject("SELECT count(*) FROM flyway_schema_history WHERE success", Integer.class)).isEqualTo(2);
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
