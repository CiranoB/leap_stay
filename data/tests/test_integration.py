import logging
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from threading import Event
from unittest.mock import Mock

import pytest
from sqlalchemy import event, func, select
from test_browser import PORTO
from test_hostelworld import STAY

from scraper.cli import run
from scraper.domain import Offer, stays_for_run

NOW = datetime(2026, 12, 1, 12, tzinfo=UTC)


def count(store, table):
    with store.engine.connect() as connection:
        return connection.scalar(select(func.count()).select_from(table))


def test_entrypoint_browser_database_and_repeat_skip(store, fixture_provider, caplog):
    provider, requests = fixture_provider()
    answers = iter(["n", ""])
    output = []
    with caplog.at_level(logging.INFO):
        assert (
            run(store, provider.fetch, lambda _: next(answers), output.append, date(2026, 12, 1))
            == 0
        )
        initial = len(requests)
        answers = iter(["n", ""])
        assert (
            run(store, provider.fetch, lambda _: next(answers), lambda _: None, date(2026, 12, 2))
            == 0
        )
    assert len(requests) == initial
    assert caplog.text.count("SKIP Porto") == 3
    assert output == [
        f"{destination.city}, {destination.country}"
        for destination in store.list_destinations()[:5]
    ]
    assert count(store, store.observations) == 15
    with store.engine.connect() as connection:
        observations = connection.execute(select(store.observations)).mappings().all()
    assert {row["arrival"] for row in observations} == {
        stay.arrival for stay in stays_for_run(date(2026, 12, 1))
    }
    assert all(row["departure"].weekday() == 0 for row in observations)
    assert all(row["observed_at"].tzinfo is not None for row in observations)
    assert sorted(row["price_per_night"] for row in observations) == sorted(
        [Decimal(index) for index in range(1, 6)] * 3
    )


def test_database_city_options_and_optional_expansion(store):
    with store.engine.begin() as connection:
        connection.execute(
            store.destinations.insert().values(
                city="A Test City", country="Test", hostelworldurl=PORTO.hostelworldurl
            )
        )
    try:
        answers = iter(["yes", "A Test City"])
        output = []
        fetch = Mock(return_value=[])
        assert run(store, fetch, lambda _: next(answers), output.append, date(2026, 12, 1)) == 0
        assert output[:5] == [
            f"{destination.city}, {destination.country}"
            for destination in store.list_destinations()[:5]
        ]
        assert len(output) == len(store.list_destinations()) + 5
        assert fetch.call_args.args[0].city == "A Test City"
    finally:
        with store.engine.begin() as connection:
            connection.execute(
                store.destinations.delete().where(store.destinations.c.city == "A Test City")
            )


def test_freshness_boundary_and_history(store):
    fetch = Mock(return_value=[Offer("1", "Hostel", "https://example.test/", Decimal(30))])
    assert store.collect(PORTO, STAY, fetch, lambda: NOW)
    assert not store.collect(PORTO, STAY, fetch, lambda: NOW + timedelta(hours=24, microseconds=-1))
    assert store.collect(PORTO, STAY, fetch, lambda: NOW + timedelta(hours=24))
    assert fetch.call_count == 2
    assert count(store, store.observations) == 2
    with store.engine.connect() as connection:
        assert connection.scalar(select(func.min(store.observations.c.observed_at))) == NOW


def test_empty_result_preserves_old_observations_and_is_not_cached(store, caplog):
    existing = Offer("1", "Hostel", "https://example.test/", Decimal(30))
    assert store.collect(PORTO, STAY, lambda *_: [existing], lambda: NOW)
    empty = Mock(return_value=[])
    with caplog.at_level(logging.WARNING):
        assert store.collect(PORTO, STAY, empty, lambda: NOW + timedelta(hours=25))
        assert store.collect(PORTO, STAY, empty, lambda: NOW + timedelta(hours=26))
    assert empty.call_count == 2
    assert "previous observations retained" in caplog.text
    assert count(store, store.observations) == 1
    with store.engine.connect() as connection:
        observation = connection.execute(select(store.observations)).mappings().one()
    assert observation["price_per_night"] == Decimal(30)
    assert observation["observed_at"] == NOW


def test_failure_is_not_cached(store):
    failing = Mock(side_effect=RuntimeError("blocked"))
    for _ in range(2):
        with pytest.raises(RuntimeError, match="blocked"):
            store.collect(PORTO, stays_for_run(date(2026, 12, 1))[1], failing, lambda: NOW)
    assert failing.call_count == 2
    assert count(store, store.observations) == 0


def test_write_failure_rolls_back_observations(store):
    def fail_observation(connection, cursor, statement, parameters, context, executemany):
        if statement.startswith("INSERT INTO hostel_price_observations"):
            raise RuntimeError("write failed")

    event.listen(store.engine, "before_cursor_execute", fail_observation)
    try:
        with pytest.raises(RuntimeError, match="write failed"):
            store.collect(
                PORTO, STAY, lambda *_: [Offer("1", "Hostel", "https://example.test/", Decimal(30))]
            )
    finally:
        event.remove(store.engine, "before_cursor_execute", fail_observation)
    assert count(store, store.observations) == 0


def test_concurrent_identical_runs_fetch_only_once(store):
    started = Event()
    release = Event()
    attempts = []

    def fetch(*_):
        attempts.append(True)
        started.set()
        assert release.wait(10)
        return [Offer("1", "Hostel", "https://example.test/", Decimal(30))]

    with ThreadPoolExecutor(max_workers=2) as pool:
        first = pool.submit(store.collect, PORTO, STAY, fetch, lambda: NOW)
        assert started.wait(10)
        second = pool.submit(store.collect, PORTO, STAY, fetch, lambda: NOW)
        release.set()
        assert sorted([first.result(15), second.result(15)]) == [False, True]
    assert len(attempts) == 1


def test_database_failure_prevents_provider_access(store):
    fetch = Mock()

    def unavailable(*_):
        raise RuntimeError("database unavailable")

    event.listen(store.engine, "before_cursor_execute", unavailable)
    try:
        with pytest.raises(RuntimeError, match="database unavailable"):
            store.collect(PORTO, STAY, fetch)
    finally:
        event.remove(store.engine, "before_cursor_execute", unavailable)
    fetch.assert_not_called()
