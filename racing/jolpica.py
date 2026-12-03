import time

import requests

BASE_URL = "https://api.jolpi.ca/ergast/f1"
PAGE_LIMIT = 100
REQUEST_DELAY = 0.5  # seconds between requests, stays under the burst limit
TIMEOUT = 20


class JolpicaError(Exception):
    pass


def _get(path, params=None, retries=3):
    url = f"{BASE_URL}/{path}.json"
    for attempt in range(1, retries + 1):
        try:
            response = requests.get(url, params=params, timeout=TIMEOUT)
            if response.status_code == 429:
                raise JolpicaError("rate limited (429)")
            response.raise_for_status()
            data = response.json()["MRData"]
            time.sleep(REQUEST_DELAY)
            return data
        except (requests.RequestException, JolpicaError, ValueError, KeyError) as exc:
            if attempt == retries:
                raise JolpicaError(f"{url} failed: {exc}") from exc
            time.sleep(5 * attempt)


def _get_all(path, table, key):
    """Fetch every page of a list endpoint and return the combined list."""
    items, offset = [], 0
    while True:
        data = _get(path, {"limit": PAGE_LIMIT, "offset": offset})
        items.extend(data[table][key])
        offset += PAGE_LIMIT
        if offset >= int(data["total"]):
            return items


def fetch_races(season="current"):
    return _get_all(f"{season}/races", "RaceTable", "Races")


def fetch_results(season="current"):
    return _get_all(f"{season}/results", "RaceTable", "Races")

def fetch_sprints(season="current"):
    return _get_all(f"{season}/sprint", "RaceTable", "Races")