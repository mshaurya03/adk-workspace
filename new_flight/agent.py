"""Drop-in agent.py: date-specific, one-way fares via SerpApi."""
import json
import os
import re
from datetime import date, datetime, timezone
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import urlopen
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from google.adk.agents.llm_agent import Agent


def _fetch(params: dict, key: str) -> tuple[dict, str]:
    url = "https://serpapi.com/search.json?" + urlencode({**params, "api_key": key})
    try:
        with urlopen(url, timeout=18) as response:
            data = json.load(response)
    except HTTPError as exc:
        # Do not echo the URL, response body, or exception: they can contain the key.
        reason = {401: "invalid_serpapi_key", 429: "provider_rate_or_quota_limit"}
        return {}, reason.get(exc.code, f"provider_http_{exc.code}")
    except (URLError, TimeoutError, ValueError):
        return {}, "provider_request_failed"
    if isinstance(data, dict) and isinstance(data.get("error"), str):
        if data["error"].strip().rstrip(".") == "Google hasn't returned any results for this query":
            return {}, "no_results"
    if not isinstance(data, dict) or data.get("error"):
        return {}, "provider_reported_error"
    if data.get("search_metadata", {}).get("status") != "Success":
        return {}, "provider_response_not_successful"
    return data, ""


def _link(value):
    if isinstance(value, str):
        parts = urlsplit(value)
        if (parts.scheme == "https" and parts.hostname
                and not parts.username and "api_key" not in parts.query.lower()):
            return value
    return None


def search_current_fares(origin: str, destination: str, departure_date: str) -> dict:
    """Search one-way economy flights for one adult, in USD.

    Args:
        origin: Exact three-letter departure airport code, for example DFW.
        destination: Exact three-letter arrival airport code, for example CUN.
        departure_date: Local departure date in YYYY-MM-DD format.
    """
    origin, destination = origin.strip().upper(), destination.strip().upper()
    if (origin == destination or not re.fullmatch(r"[A-Z]{3}", origin)
            or not re.fullmatch(r"[A-Z]{3}", destination)):
        return {"status": "invalid_input", "reason": "Enter two distinct IATA airport codes."}
    try:
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", departure_date):
            raise ValueError
        requested = date.fromisoformat(departure_date)
    except ValueError:
        return {"status": "invalid_input", "reason": "Use YYYY-MM-DD."}
    # Reject dates already in the past everywhere, without rejecting a valid
    # same-day date at an origin that is behind the server's timezone.
    try:
        earliest_today = datetime.now(ZoneInfo("Etc/GMT+12")).date()
    except ZoneInfoNotFoundError:
        from datetime import timedelta
        earliest_today = datetime.now(timezone(timedelta(hours=-12))).date()
    if requested < earliest_today:
        return {"status": "invalid_input", "reason": "Departure date is in the past."}

    key = os.getenv("SERPAPI_API_KEY", "").strip()
    if not key:
        return {"status": "provider_error", "reason": "missing_SERPAPI_API_KEY", "flights": []}
    query = dict(engine="google_flights", departure_id=origin, arrival_id=destination,
                 outbound_date=departure_date, type=2, currency="USD", hl="en",
                 adults=1, travel_class=1, stops=2, sort_by=2, no_cache="true")
    data, err = _fetch(query, key)
    if err:
        status = "no_results" if err == "no_results" else "provider_error"
        return {"status": status, "reason": err, "flights": []}

    ranked = {}
    for raw in (data.get("best_flights") or []) + (data.get("other_flights") or []):
        legs = raw.get("flights") or []
        if not 1 <= len(legs) <= 2:
            continue
        first = legs[0].get("departure_airport") or {}
        last = legs[-1].get("arrival_airport") or {}
        if (first.get("id") != origin or last.get("id") != destination
                or str(first.get("time", "")).split(" ")[0] != departure_date):
            continue
        price = raw.get("price")
        if type(price) is not int or price <= 0:
            continue
        identity = tuple((leg.get("flight_number"),
                          (leg.get("departure_airport") or {}).get("time"),
                          (leg.get("arrival_airport") or {}).get("id")) for leg in legs)
        row = dict(flights=[dict(number=leg.get("flight_number"), airline=leg.get("airline"),
                                 departure=leg.get("departure_airport"),
                                 arrival=leg.get("arrival_airport")) for leg in legs],
                   stops=len(legs) - 1, search_price_usd=price,
                   booking_price_usd=None, status="not_rechecked")
        token = raw.get("booking_token")
        existing = ranked.get(identity)
        if not existing or price < existing[0] or (price == existing[0] and token):
            ranked[identity] = (price, row, token)

    chosen = sorted(ranked.values(), key=lambda x: x[0])[:10]
    checked = 0
    for _, row, token in chosen:
        if not token:
            row["check_reason"] = "no_booking_token"
            continue
        if checked == 3:
            row["check_reason"] = "check_limit"
            continue
        checked += 1
        quote, err = _fetch({**query, "booking_token": token}, key)
        if err:
            row["check_reason"] = err
            continue
        offers = []
        for option in quote.get("booking_options") or []:
            offer = option.get("together") or {}
            price = offer.get("price")
            if type(price) is int and price > 0:
                offers.append(offer)
        if not offers:
            row["check_reason"] = "no_priced_booking_option"
            continue
        offer = min(offers, key=lambda o: o["price"])
        row["booking_price_usd"] = offer["price"]
        row["booking_provider"] = offer.get("book_with")
        row["status"] = ("booking_option_found" if offer["price"] == row["search_price_usd"]
                         else "price_changed")
        request = offer.get("booking_request") or {}
        if not request.get("post_data"):
            row["booking_link"] = _link(request.get("url"))
        if not row.get("booking_link"):
            row["booking_link_note"] = "No direct click-through link was supplied for this quote."

    metadata = data.get("search_metadata") or {}
    flights = [row for _, row, _ in chosen]
    flights.sort(key=lambda r: r["booking_price_usd"] or r["search_price_usd"])
    return {
        "status": "results" if flights else "no_results",
        "searched_for": {"origin": origin, "destination": destination, "date": departure_date,
                         "trip": "one_way", "cabin": "economy", "adults": 1, "currency": "USD"},
        "fetched_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "google_flights_search_link": _link(metadata.get("google_flights_url")),
        "flights": flights,
    }


root_agent = Agent(
    name="root_agent",
    model="gemini-3.5-flash",
    description="Looks up current one-way fares from a flight data provider.",
    instruction=(
        "This agent supports one-way economy fares for one adult in USD only. "
        "Ask for exact airports and an explicit YYYY-MM-DD departure date when unclear. "
        "Do not convert requests for round trips, different cabins, or parties into one-way quotes. "
        "Call search_current_fares on every new supported request; never reuse chat prices. "
        "Report only the tool's fares and exact dates, up to ten, without alternate airports or dates. "
        "Give stops, prices, fare status and fetch time. If a booking option changed, show both amounts. "
        "Keep not_rechecked results, label their price as a search quote, and do not claim checkout was verified. "
        "Only show booking_link when supplied; label google_flights_search_link as a search link, never a booking link. "
        "Do not invent a price or link. Report provider_error separately from no_results."
    ),
    tools=[search_current_fares],
)

