from calendar import monthrange
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo


@dataclass(frozen=True)
class Destination:
    city: str
    country: str
    hostelworldurl: str | None


@dataclass(frozen=True)
class Stay:
    arrival: date
    departure: date


@dataclass(frozen=True)
class Offer:
    property_id: str
    name: str
    url: str
    price_per_night: Decimal
    currency: str = "EUR"


def add_months(value: date, months: int) -> date:
    year, month_index = divmod(value.year * 12 + value.month - 1 + months, 12)
    month = month_index + 1
    return date(year, month, min(value.day, monthrange(year, month)[1]))


def stays_for_run(today: date | None = None) -> tuple[Stay, ...]:
    today = today or datetime.now(ZoneInfo("Europe/Lisbon")).date()
    targets = (today + timedelta(days=14), add_months(today, 2), add_months(today, 6))
    arrivals = [target + timedelta(days=(4 - target.weekday()) % 7) for target in targets]
    return tuple(dict.fromkeys(Stay(arrival, arrival + timedelta(days=3)) for arrival in arrivals))


def cheapest(offers: list[Offer]) -> list[Offer]:
    unique: dict[str, Offer] = {}
    for offer in offers:
        if (
            not offer.property_id
            or not offer.name
            or not offer.url.startswith("https://")
            or offer.currency != "EUR"
            or not offer.price_per_night.is_finite()
            or offer.price_per_night <= 0
        ):
            raise ValueError("Invalid or non-comparable dorm offer")
        previous = unique.get(offer.property_id)
        if previous is None or offer.price_per_night < previous.price_per_night:
            unique[offer.property_id] = offer
    return sorted(unique.values(), key=lambda offer: (offer.price_per_night, offer.property_id))[:5]
