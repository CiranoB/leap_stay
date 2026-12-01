import logging
from decimal import Decimal
from urllib.parse import parse_qs, quote, urlencode, urljoin, urlsplit, urlunsplit

from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
from playwright.sync_api import sync_playwright

from scraper.domain import Destination, Offer, Stay

LOGGER = logging.getLogger(__name__)
API_PATH = "/legacy-hwapi-service/2.2/"


class ProviderError(RuntimeError):
    pass


def money(price: dict) -> Decimal:
    if price.get("currency") != "EUR":
        raise ProviderError("Provider returned a non-EUR price")
    amount = Decimal(str(price["value"]))
    if not amount.is_finite() or amount < 0:
        raise ProviderError("Provider returned an invalid price")
    return amount


def parse_dorm_price(property_data: dict) -> Decimal | None:
    if "lowestDormPricePerNight" not in property_data:
        raise ProviderError("Property listing is missing its dorm starting price")
    price = property_data["lowestDormPricePerNight"]
    if price is None:
        return None
    amount = money(price)
    if amount <= 0:
        raise ProviderError("Provider returned an invalid dorm starting price")
    return amount


def listing_properties(data: dict) -> list[dict]:
    properties = data["properties"]
    pagination = data["pagination"]
    if (
        not isinstance(properties, list)
        or pagination["next"]
        or pagination["numberOfPages"] not in (0, 1)
        or pagination["totalNumberOfItems"] != len(properties)
    ):
        raise ProviderError("Incomplete property listing; refusing to rank a partial search")
    return properties


class Hostelworld:
    def __init__(self, headless: bool = True):
        self.headless = headless
        self.manager = None
        self.browser = None
        self.context = None

    def __enter__(self):
        return self

    def start(self):
        if self.context is None:
            self.manager = sync_playwright().start()
            self.browser = self.manager.chromium.launch(headless=self.headless)
            self.context = self.browser.new_context(locale="en-GB")
            self.context.set_default_timeout(30_000)
        return self.context

    def __exit__(self, *_):
        try:
            if self.browser is not None:
                self.browser.close()
        finally:
            if self.manager is not None:
                self.manager.stop()

    def response_data(self, response, stay: Stay) -> dict:
        if response.status != 200:
            raise ProviderError(f"Provider returned HTTP {response.status}; not an empty result")
        query = parse_qs(urlsplit(response.url).query)
        if any(
            query.get(key) != [value]
            for key, value in {
                "date-start": stay.arrival.isoformat(),
                "num-nights": "3",
                "guests": "1",
            }.items()
        ):
            raise ProviderError("Provider response has unexpected stay dates or occupancy")
        return response.json()

    def read_listing(self, page, response, stay: Stay) -> list[dict]:
        data = self.response_data(response, stay)
        pagination = data["pagination"]
        expected_pages = pagination["numberOfPages"]
        expected_total = pagination["totalNumberOfItems"]
        properties = list(data["properties"])
        origin = urlsplit(response.url)
        visited = {response.url}
        while pagination["next"]:
            next_url = urljoin(response.url, pagination["next"])
            target = urlsplit(next_url)
            if (
                target.scheme != "https"
                or target.netloc != origin.netloc
                or target.path != origin.path
                or next_url in visited
                or len(visited) >= expected_pages
            ):
                raise ProviderError("Invalid or repeated property pagination link")
            visited.add(next_url)
            response = page.goto(next_url, wait_until="domcontentloaded")
            data = self.response_data(response, stay)
            pagination = data["pagination"]
            if (
                pagination["numberOfPages"] != expected_pages
                or pagination["totalNumberOfItems"] != expected_total
            ):
                raise ProviderError("Property listing changed during pagination")
            properties.extend(data["properties"])
        if expected_pages not in (0, len(visited)):
            raise ProviderError("Incomplete property pagination")
        return listing_properties(
            {
                "properties": properties,
                "pagination": {
                    "next": "",
                    "numberOfPages": 1,
                    "totalNumberOfItems": expected_total,
                },
            }
        )

    def fetch(self, destination: Destination, stay: Stay) -> list[Offer]:
        source = urlsplit(destination.hostelworldurl or "")
        if source.scheme != "https" or source.hostname != "www.hostelworld.com":
            raise ProviderError("Destination must have an HTTPS Hostelworld URL")
        page = self.start().new_page()
        try:
            page.goto(destination.hostelworldurl, wait_until="domcontentloaded")
            link = page.locator('a[href*="/pwa/s?"]').first
            link.wait_for(state="attached")
            search_url = urlsplit(urljoin(page.url, link.get_attribute("href")))
            if search_url.hostname != "www.hostelworld.com" or search_url.path != "/pwa/s":
                raise ProviderError("Unrecognized provider search link")
            query = parse_qs(search_url.query)
            city_id = query["id"][0]
            query.update(
                {
                    "from": [stay.arrival.isoformat()],
                    "to": [stay.departure.isoformat()],
                    "guests": ["1"],
                    "page": ["1"],
                    "currency": ["EUR"],
                    "display": ["list"],
                }
            )
            url = urlunsplit(search_url._replace(query=urlencode(query, doseq=True)))
            with page.expect_response(
                lambda response: (
                    urlsplit(response.url).path == f"{API_PATH}cities/{city_id}/properties/"
                )
            ) as pending:
                page.goto(url, wait_until="domcontentloaded")
            properties = self.read_listing(page, pending.value, stay)
            offers = []
            seen = set()
            for property_data in properties:
                property_id = str(property_data["id"])
                if property_id in seen:
                    continue
                seen.add(property_id)
                price = parse_dorm_price(property_data)
                if price is None:
                    continue
                name = property_data["name"]
                path = "/pwa/hosteldetails.php/{}/{}/{}".format(
                    quote(name.replace(" ", "-"), safe=""),
                    quote(destination.city.replace(" ", "-"), safe=""),
                    property_id,
                )
                url = (
                    "https://www.hostelworld.com"
                    + path
                    + "?"
                    + urlencode(
                        {
                            "from": stay.arrival.isoformat(),
                            "to": stay.departure.isoformat(),
                            "guests": 1,
                        }
                    )
                )
                offers.append(
                    Offer(property_id, name, url, price)
                )
            return offers
        except PlaywrightTimeoutError as error:
            raise ProviderError(
                "Provider page timed out or was blocked; search remains retryable"
            ) from error
        except (KeyError, TypeError, ValueError) as error:
            raise ProviderError(
                f"Unrecognized provider data; search remains retryable: {error}"
            ) from error
        finally:
            page.close()
