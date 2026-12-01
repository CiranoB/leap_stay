from decimal import Decimal

import pytest
from test_hostelworld import STAY

from scraper.domain import Destination, cheapest
from scraper.hostelworld import ProviderError

PORTO = Destination(
    "Porto", "Portugal", "https://www.hostelworld.com/hostels/europe/portugal/porto/"
)


def test_real_chromium_collects_date_selected_nightly_dorm_prices(fixture_provider):
    provider, requests = fixture_provider()
    offers = cheapest(provider.fetch(PORTO, STAY))
    assert [offer.property_id for offer in offers] == ["1", "2", "3", "4", "5"]
    assert [offer.price_per_night for offer in offers] == [
        Decimal(value) for value in range(1, 6)
    ]
    assert requests.count("/legacy-hwapi-service/2.2/cities/3871/properties/") == 1
    assert not any("/availability/" in path for path in requests)


@pytest.mark.parametrize("mode", ["blocked", "partial", "malformed"])
def test_browser_errors_are_not_empty_availability(fixture_provider, mode):
    provider, _ = fixture_provider(mode)
    with pytest.raises(ProviderError):
        provider.fetch(PORTO, STAY)


def test_confirmed_empty_search(fixture_provider):
    provider, _ = fixture_provider("empty")
    assert provider.fetch(PORTO, STAY) == []


def test_pagination_includes_cheapest_properties_on_second_page(fixture_provider):
    provider, requests = fixture_provider("paginated")
    offers = cheapest(provider.fetch(PORTO, STAY))
    assert [offer.property_id for offer in offers] == ["1", "2", "3", "4", "5"]
    assert len([path for path in requests if "/cities/" in path]) == 2
