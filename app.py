from flask import Flask, render_template, request
import requests
from typing import Any, Dict, Optional, Tuple, Set, List, cast
import re
import time

app = Flask(__name__)

SWAPI_BASE = "https://swapi.py4e.com/api"


def fetch_json(url: str) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
    """Fetch a URL and return (json, error). Error is 'not_found' for 404s."""
    try:
        resp = requests.get(url, timeout=10)
        if resp.status_code == 404:
            return None, "not_found"
        if resp.status_code != 200:
            return None, f"SWAPI returned status {resp.status_code}"
        return resp.json(), None
    except requests.RequestException as e:
        return None, str(e)

# ---- People ID cache and helpers ----
people_cache_valid_ids: Set[int] = set()
people_cache_count: int = 0
people_cache_last_updated: float = 0.0


def _extract_id_from_url(url: str) -> Optional[int]:
    m = re.search(r"/people/(\d+)/?", url)
    if not m:
        return None
    try:
        return int(m.group(1))
    except ValueError:
        return None


def refresh_people_cache() -> Optional[str]:
    """Fetch all people pages, cache valid IDs and total count. Returns error string on failure."""
    first_url = f"{SWAPI_BASE}/people"
    data, err = fetch_json(first_url)
    if err or not data:
        return err or "No data returned"

    valid_ids: Set[int] = set()
    count = int(data.get("count", 0) or 0)

    next_url = first_url
    page_data = data

    while next_url and page_data:
        results = cast(List[Dict[str, Any]], page_data.get("results") or [])
        for item in results:
            url = item.get("url")
            if isinstance(url, str):
                pid = _extract_id_from_url(url)
                if pid:
                    valid_ids.add(pid)
        # follow pagination
        next_url = page_data.get("next")
        if next_url:
            page_data, err = fetch_json(next_url)
            if err:
                return err

    global people_cache_valid_ids, people_cache_count, people_cache_last_updated
    people_cache_valid_ids.clear()
    people_cache_valid_ids.update(valid_ids)
    people_cache_count = count or (max(valid_ids) if valid_ids else 0)
    people_cache_last_updated = time.time()
    return None


def get_missing_people_ids(force_refresh: bool = False) -> Tuple[List[int], Optional[str]]:
    # Refresh cache if empty or forced
    if not people_cache_valid_ids or force_refresh:
        err = refresh_people_cache()
        if err:
            return [], err

    count = people_cache_count
    if count <= 0 and people_cache_valid_ids:
        count = max(people_cache_valid_ids)

    missing = [i for i in range(1, count + 1) if i not in people_cache_valid_ids]
    return missing, None


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/character", methods=["GET", "POST"])
def character():
    error: Optional[str] = None
    character_data: Optional[Dict[str, str]] = None
    homeworld_name: Optional[str] = None
    film_titles: List[str] = []

    if request.method == "POST":
        char_id = request.form.get("character_id", "").strip()
        if not char_id.isdigit():
            error = "Please enter a valid numeric character ID."
        else:
            url = f"{SWAPI_BASE}/people/{char_id}"
            data_json, err = fetch_json(url)
            if err == "not_found" or (data_json and data_json.get("detail") == "Not found"):
                error = "Character not found. Try a different ID."
            elif err:
                error = f"Could not fetch character: {err}"
            elif not data_json:
                error = "Character data is empty. Please try again."
            else:
                def _s(v: Any) -> str:
                    return "" if v is None else str(v)

                character_data = {
                    "name": _s(data_json.get("name")),
                    "height": _s(data_json.get("height")),
                    "mass": _s(data_json.get("mass")),
                    "hair_color": _s(data_json.get("hair_color")),
                    "eye_color": _s(data_json.get("eye_color")),
                    "homeworld": _s(data_json.get("homeworld")),
                }
                # Stretch: fetch homeworld name if available
                homeworld_url: Optional[str] = character_data.get("homeworld") or None
                if homeworld_url:
                    hw_data, hw_err = fetch_json(homeworld_url)
                    if not hw_err and hw_data and hw_data.get("name"):
                        homeworld_name = str(hw_data.get("name"))

                # Displaying Lists: fetch film titles
                films_list = cast(List[str], data_json.get("films") or [])
                for f_url in films_list:
                    f_data, f_err = fetch_json(f_url)
                    if not f_err and f_data and f_data.get("title"):
                        film_titles.append(str(f_data.get("title")))

    return render_template(
        "character.html",
        error=error,
        character=character_data,
        homeworld_name=homeworld_name,
        films=film_titles,
    )


@app.route("/missing-people")
def missing_people():
    force = request.args.get("refresh") == "1"
    missing, err = get_missing_people_ids(force_refresh=force)
    error = None
    if err:
        error = f"Could not compute missing IDs: {err}"
    return render_template("missing_people.html", missing_ids=missing, error=error, last_updated=people_cache_last_updated)


if __name__ == "__main__":
    app.run(debug=True)
