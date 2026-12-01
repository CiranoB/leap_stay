from datetime import date
from decimal import Decimal

import pytest

from scraper.domain import Stay
from scraper.hostelworld import ProviderError, listing_properties, parse_dorm_price

STAY = Stay(date(2026, 12, 18), date(2026, 12, 21))


def test_selected_date_dorm_price_is_per_night():
    data = {
        "lowestDormPricePerNight": {"value": "10.25", "currency": "EUR"},
        "lowestPrivatePricePerNight": {"value": "100.00", "currency": "EUR"},
    }
    assert parse_dorm_price(data) == Decimal("10.25")


def test_missing_dorm_price_is_unrecognized_but_null_means_unavailable():
    assert parse_dorm_price({"lowestDormPricePerNight": None}) is None
    with pytest.raises(ProviderError, match="missing"):
        parse_dorm_price({"rooms": {"dorms": []}})


@pytest.mark.parametrize(
    "price",
    [
        {"value": "10.00", "currency": "USD"},
        {"value": "0", "currency": "EUR"},
        {"value": "NaN", "currency": "EUR"},
    ],
)
def test_rejects_invalid_dorm_prices(price):
    with pytest.raises(ProviderError):
        parse_dorm_price({"lowestDormPricePerNight": price})


def test_listing_requires_complete_results():
    data = {
        "properties": [],
        "pagination": {"next": "", "numberOfPages": 0, "totalNumberOfItems": 0},
    }
    assert listing_properties(data) == []
    data["pagination"]["next"] = "next-page"
    with pytest.raises(ProviderError, match="Incomplete"):
        listing_properties(data)
