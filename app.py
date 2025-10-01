from flask import Flask, render_template, request
import requests
from typing import Any, Dict, Optional, Tuple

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


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/character", methods=["GET", "POST"])
def character():
    error: Optional[str] = None
    character_data: Optional[Dict[str, str]] = None
    homeworld_name: Optional[str] = None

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

    return render_template(
        "character.html",
        error=error,
        character=character_data,
        homeworld_name=homeworld_name,
    )


if __name__ == "__main__":
    app.run(debug=True)
