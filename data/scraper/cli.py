import argparse
import logging
from collections.abc import Callable
from datetime import date

from playwright.sync_api import Error as PlaywrightError
from sqlalchemy.exc import SQLAlchemyError

from scraper.domain import Destination, stays_for_run
from scraper.hostelworld import Hostelworld, ProviderError
from scraper.storage import Store

LOGGER = logging.getLogger(__name__)


def choose_destination(
    options: list[Destination],
    ask: Callable[[str], str] = input,
    display: Callable[[str], None] = print,
) -> Destination:
    if not options:
        raise ValueError("No destinations in the database; run the backend migrations first")
    for destination in options[:5]:
        display(f"{destination.city}, {destination.country}")
    if ask("Show the entire destination list? [y/N]: ").strip().casefold() in {"y", "yes"}:
        for destination in options:
            display(f"{destination.city}, {destination.country}")
    while True:
        city = ask("Which city should I check? [Porto]: ").strip() or "Porto"
        matches = [
            destination
            for destination in options
            if city.casefold()
            in {
                destination.city.casefold(),
                f"{destination.city}, {destination.country}".casefold(),
            }
        ]
        if len(matches) > 1:
            countries = ", ".join(destination.country for destination in matches)
            country = ask(f"Which country ({countries})? ").strip().casefold()
            matches = [
                destination for destination in matches if destination.country.casefold() == country
            ]
        if len(matches) == 1:
            if not matches[0].hostelworldurl:
                raise ValueError("Selected destination has no Hostelworld URL")
            return matches[0]
        display("Unknown or ambiguous destination; enter a database city or City, Country.")


def run(store: Store, fetch: Callable, ask=input, display=print, today: date | None = None) -> int:
    destination = choose_destination(store.list_destinations(), ask, display)
    failed = False
    for stay in stays_for_run(today):
        try:
            store.collect(destination, stay, fetch)
        except Exception:
            failed = True
            LOGGER.exception("FAILED %s %s to %s", destination.city, stay.arrival, stay.departure)
    return int(failed)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Collect three weekend dorm stays from Hostelworld"
    )
    parser.add_argument("--headed", action="store_true", help="Show the Chromium browser")
    arguments = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    store = None
    try:
        store = Store()
        with Hostelworld(headless=not arguments.headed) as provider:
            return run(store, provider.fetch)
    except (
        SQLAlchemyError,
        ProviderError,
        PlaywrightError,
        ValueError,
        OSError,
        EOFError,
        KeyboardInterrupt,
    ) as error:
        LOGGER.error("Collection stopped: %s", error)
        return 1
    finally:
        if store is not None:
            store.engine.dispose()
