from google.adk.agents import Agent
import json
import os
import re
from datetime import date, datetime, timedelta, timezone
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import urlopen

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


def _search_day(origin, destination, departure_date, key):
    query = dict(engine="google_flights", departure_id=origin, arrival_id=destination,
                 outbound_date=departure_date, type=2, currency="USD", hl="en",
                 adults=1, travel_class=1, stops=2, sort_by=2, no_cache="true")
    data, err = _fetch(query, key)
    if err:
        return [], None, err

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
        row = dict(departure_date=departure_date, flights=[dict(number=leg.get("flight_number"), airline=leg.get("airline"),
                                 departure=leg.get("departure_airport"),
                                 arrival=leg.get("arrival_airport")) for leg in legs],
                   stops=len(legs) - 1, search_price_usd=price,
                   booking_price_usd=None, status="not_rechecked")
        token = raw.get("booking_token")
        existing = ranked.get(identity)
        if not existing or price < existing[0] or (price == existing[0] and token):
            ranked[identity] = (price, row, token)

    metadata = data.get("search_metadata") or {}
    link = _link(metadata.get("google_flights_url"))
    return [(price, row, token, query) for price, row, token in ranked.values()], link, ""


def _check_booking_options(candidates, key):
    checked = 0
    for _, row, token, query in candidates:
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
            if err in ("invalid_serpapi_key", "provider_rate_or_quota_limit"):
                break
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


def _week_dates(week: str, today: date):
    text = " ".join(week.lower().replace("_", " ").replace(",", " ").split())
    if text == "this week":
        return today, today + timedelta(days=6 - today.weekday())
    if text == "next week":
        start = today + timedelta(days=7 - today.weekday())
        return start, start + timedelta(days=6)

    text = re.sub(r"^(?:the )?(?:week )?(?:starting|starts|beginning|of|from)(?: on)? ", "", text)
    match = re.fullmatch(r"([a-z]+)\.? *(\d{1,2})(?:st|nd|rd|th)?(?: (\d{4}))?", text)
    if not match:
        raise ValueError("Choose this week, next week, or a start date like Jan 15.")
    name, day, year = match.groups()
    months = "january february march april may june july august september october november december".split()
    month = next((i for i, m in enumerate(months, 1) if name in (m, m[:3])), None)
    if not month:
        raise ValueError("Which month should the week start in?")
    years = [int(year)] if year else range(today.year, today.year + 9)
    for y in years:
        try:
            start = date(y, month, int(day))
            end = start + timedelta(days=6)
        except (ValueError, OverflowError):
            continue
        if start >= today:
            return start, end
    raise ValueError("Choose a valid start date today or later, such as Jan 15.")


def search_flight_week(origin: str, destination: str, week: str) -> dict:
    """Find the cheapest one-way economy flights for one adult in the requested week.

    Args:
        origin: Departure airport code, e.g. DFW.
        destination: Arrival airport code, e.g. CUN.
        week: User's exact week phrase, e.g. this week, next week, Dec 1 or Jan 15.
    """
    origin, destination = origin.strip().upper(), destination.strip().upper()
    if (origin == destination or not re.fullmatch(r"[A-Z]{3}", origin)
            or not re.fullmatch(r"[A-Z]{3}", destination)):
        return {"status": "invalid_input", "reason": "Enter two distinct IATA airport codes."}
    try:
        start, end = _week_dates(week, date.today())
    except ValueError as exc:
        return {"status": "invalid_input", "reason": str(exc)}
    days = (end - start).days + 1

    key = os.getenv("SERPAPI_API_KEY", "").strip()
    if not key:
        return {"status": "provider_error", "reason": "missing_SERPAPI_API_KEY", "flights": []}

    candidates, daily = [], []
    for i in range(days):
        current = (start + timedelta(days=i)).isoformat()
        found, link, err = _search_day(origin, destination, current, key)
        if err and err != "no_results":
            daily.append({"date": current, "status": "provider_error", "reason": err})
            if err in ("invalid_serpapi_key", "provider_rate_or_quota_limit"):
                daily.extend({"date": (start + timedelta(days=j)).isoformat(),
                              "status": "not_searched", "reason": err}
                             for j in range(i + 1, days))
                break
            continue
        candidates.extend(found)
        daily.append({"date": current, "status": "results" if found else "no_results",
                      "google_flights_search_link": link})

    candidates.sort(key=lambda c: c[0])
    incomplete = any(day["status"] in ("provider_error", "not_searched") for day in daily)
    if not any(day.get("reason") in ("invalid_serpapi_key", "provider_rate_or_quota_limit") for day in daily):
        _check_booking_options(candidates, key)
    flights = [row for _, row, _, _ in candidates]
    flights.sort(key=lambda r: (r["booking_price_usd"] or r["search_price_usd"], r["departure_date"]))
    if incomplete:
        status = "partial_results" if flights else "provider_error"
    else:
        status = "results" if flights else "no_results"
    return {
        "status": status,
        "selected_week": f"{start:%b %d, %Y} to {end:%b %d, %Y}",
        "searched_for": {"origin": origin, "destination": destination,
                         "start_date": start.isoformat(), "end_date": end.isoformat(),
                         "trip": "one_way", "cabin": "economy", "adults": 1, "currency": "USD"},
        "fetched_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "daily_status": daily,
        "flights": flights[:10],
    }


root_agent = Agent(
    model="gemini-3.5-flash",
    name="flight_search_agent",
    description="Find cheap one-way flights for the week the traveler chooses.",
    instruction=(
        "Ask for missing airports. If the week is missing, ask: This week, next week, "
        "or a week starting on a date like Jan 15? Never choose a random week. "
        "For a follow-up week, reuse the previous route. Call search_flight_week once "
        "with the user's week wording. Preserve any explicit year. Never add a year "
        "or convert dates to numbers. Never ask for a specific date format. "
        "This week means today through Sunday. Next week means Monday through Sunday. "
        "A named date starts seven consecutive days. If invalid_input, ask for clarification. "
        "On provider errors explain the failure, without inventing fares. "
        "Show selected_week first. Show up to 10 returned flights in order with "
        "dates, airlines, times, stops, USD prices and available links. "
        "Label search quotes and booking options separately. Show both prices if changed. "
        "Do not promise checkout prices or invent links. Distinguish search links "
        "from booking links. Report failed or skipped days and provider errors."
    ),
    tools=[search_flight_week],
)
