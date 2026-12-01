from datetime import date
from unittest.mock import Mock

import pytest

from scraper.cli import choose_destination, run
from scraper.domain import Destination


@pytest.fixture
def options():
    return [
        Destination(f"City{index}", "Country", "https://example.test/") for index in range(7)
    ] + [
        Destination(
            "Porto", "Portugal", "https://www.hostelworld.com/hostels/europe/portugal/porto/"
        )
    ]


def test_only_first_five_and_default_not_displayed(options):
    output = []
    answers = iter(["n", ""])
    assert choose_destination(options, lambda _: next(answers), output.append).city == "Porto"
    assert output == [f"City{index}, Country" for index in range(5)]


def test_explicit_expansion_and_undisplayed_city(options):
    output = []
    answers = iter(["yes", "City6"])
    assert choose_destination(options, lambda _: next(answers), output.append).city == "City6"
    assert output[5:] == [f"{destination.city}, {destination.country}" for destination in options]


def test_invalid_input_reprompt_and_ambiguous_country():
    options = [Destination("City", country, "https://example.test/") for country in ["A", "B"]]
    answers = iter(["n", "Unknown", "City", "B"])
    assert choose_destination(options, lambda _: next(answers), lambda _: None).country == "B"


def test_empty_options_and_missing_url():
    with pytest.raises(ValueError, match="No destinations"):
        choose_destination([])
    answers = iter(["n", ""])
    with pytest.raises(ValueError, match="no Hostelworld URL"):
        choose_destination([Destination("Porto", "Portugal", None)], lambda _: next(answers))


def test_failed_stay_does_not_stop_others(options):
    store = Mock()
    store.list_destinations.return_value = options
    store.collect.side_effect = [True, ValueError("Incomplete result"), True]
    answers = iter(["n", ""])
    assert run(store, Mock(), lambda _: next(answers), lambda _: None, date(2026, 12, 1)) == 1
    assert store.collect.call_count == 3
