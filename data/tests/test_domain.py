from datetime import date
from decimal import Decimal

import pytest

from scraper.domain import Offer, add_months, cheapest, stays_for_run


@pytest.mark.parametrize("day", range(1, 32))
def test_stays_are_friday_to_monday_on_or_after_targets(day):
    today = date(2026, 12, day)
    targets = (
        today.fromordinal(today.toordinal() + 14),
        add_months(today, 2),
        add_months(today, 6),
    )
    for stay, target in zip(stays_for_run(today), targets, strict=True):
        assert stay.arrival.weekday() == 4
        assert stay.departure.weekday() == 0
        assert (stay.departure - stay.arrival).days == 3
        assert 0 <= (stay.arrival - target).days < 7


def test_tuesday_target_is_day_seventeen():
    today = date(2026, 12, 1)
    assert (stays_for_run(today)[0].arrival - today).days == 17


def test_month_clamping_and_friday_preserved():
    assert add_months(date(2026, 12, 31), 2) == date(2027, 2, 28)
    assert add_months(date(2023, 12, 31), 2) == date(2024, 2, 29)
    assert stays_for_run(date(2026, 12, 4))[0].arrival == date(2026, 12, 18)
    assert stays_for_run(date(2026, 12, 31))[1].arrival == date(2027, 3, 5)


def test_cheapest_distinct_properties_ignore_order_and_duplicates():
    offers = [
        Offer(str(index), "Hostel", "https://example.test/", Decimal(index))
        for index in range(7, 0, -1)
    ]
    offers.append(Offer("1", "Hostel", "https://example.test/", Decimal(20)))
    assert [offer.price_per_night for offer in cheapest(offers)] == list(
        map(Decimal, range(1, 6))
    )


@pytest.mark.parametrize("amount", ["NaN", "Infinity", "-1", "0"])
def test_invalid_prices_fail(amount):
    with pytest.raises(ValueError):
        cheapest([Offer("1", "Hostel", "https://example.test/", Decimal(amount))])
