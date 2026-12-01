import hashlib
import logging
import os
from collections.abc import Callable
from datetime import UTC, datetime, timedelta

from sqlalchemy import URL, Engine, MetaData, Table, create_engine, func, select, text
from sqlalchemy.engine import make_url

from scraper.domain import Destination, Offer, Stay, cheapest

LOGGER = logging.getLogger(__name__)


def database_url() -> URL:
    configured = os.environ.get("DATABASE_URL")
    if configured:
        return make_url(configured).set(drivername="postgresql+psycopg")
    jdbc = os.environ.get("SPRING_DATASOURCE_URL", "jdbc:postgresql://db:5432/leap_stay")
    parsed = make_url(jdbc.removeprefix("jdbc:"))
    return parsed.set(
        drivername="postgresql+psycopg",
        username=os.environ.get("SPRING_DATASOURCE_USERNAME", parsed.username or "leap_stay"),
        password=os.environ.get("SPRING_DATASOURCE_PASSWORD", parsed.password or "leap_stay_local"),
    )


def search_key(destination: Destination, stay: Stay) -> dict:
    return {
        "city": destination.city,
        "country": destination.country,
        "provider": "hostelworld",
        "arrival": stay.arrival,
        "departure": stay.departure,
        "guests": 1,
        "accommodation": "dorm",
        "currency": "EUR",
    }


class Store:
    def __init__(self, engine: Engine | None = None):
        self.engine = (
            engine if engine is not None else create_engine(database_url(), pool_pre_ping=True)
        )
        metadata = MetaData()
        self.destinations = Table("destinations", metadata, autoload_with=self.engine)
        self.observations = Table("hostel_price_observations", metadata, autoload_with=self.engine)

    def list_destinations(self) -> list[Destination]:
        with self.engine.connect() as connection:
            rows = connection.execute(
                select(
                    self.destinations.c.city,
                    self.destinations.c.country,
                    self.destinations.c.hostelworldurl,
                ).order_by(self.destinations.c.city, self.destinations.c.country)
            )
            return [Destination(*row) for row in rows]

    def collect(
        self,
        destination: Destination,
        stay: Stay,
        fetch: Callable[[Destination, Stay], list[Offer]],
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> bool:
        key = search_key(destination, stay)
        digest = hashlib.sha256(repr(tuple(key.values())).encode()).digest()
        lock_id = int.from_bytes(digest[:8], signed=True)
        with self.engine.begin() as connection:
            connection.execute(text("SELECT pg_advisory_xact_lock(:key)"), {"key": lock_id})
            now = clock()
            latest = connection.scalar(
                select(func.max(self.observations.c.observed_at)).filter_by(**key)
            )
            if latest is not None and latest > now - timedelta(hours=24):
                LOGGER.info(
                    "SKIP %s, %s %s to %s: checked %s (within 24 hours)",
                    destination.city,
                    destination.country,
                    stay.arrival,
                    stay.departure,
                    latest.isoformat(),
                )
                return False
            offers = cheapest(fetch(destination, stay))
            if not offers:
                LOGGER.warning(
                    "NO DORM PRICES %s, %s %s to %s; previous observations retained",
                    destination.city,
                    destination.country,
                    stay.arrival,
                    stay.departure,
                )
                return True
            seen = clock()
            connection.execute(
                self.observations.insert(),
                [
                    {
                        **key,
                        "property_id": offer.property_id,
                        "property_name": offer.name,
                        "source_url": offer.url,
                        "price_per_night": offer.price_per_night,
                        "observed_at": seen,
                    }
                    for offer in offers
                ],
            )
        LOGGER.info(
            "SAVED %s %s to %s: %d properties",
            destination.city,
            stay.arrival,
            stay.departure,
            len(offers),
        )
        for offer in offers:
            LOGGER.info(
                "%s: EUR %s / dorm bed per night",
                offer.name,
                offer.price_per_night,
            )
        return True
