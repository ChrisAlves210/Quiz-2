# SWAPI Explorer (Flask)

Small Flask app to explore Star Wars characters via SWAPI (https://swapi.py4e.com/).

## Features
- Search by character ID
- Displays name, height, mass, hair color, eye color
- Error handling for missing/invalid IDs
- Stretch: fetches and shows homeworld name
- Basic styling (Pico.css + custom CSS)

## Quick start

Create/activate a virtual env (optional) and install Flask and Requests.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install Flask requests
```

Run the app:

```bash
export FLASK_APP=app.py
export FLASK_ENV=development
flask run
```

Open http://127.0.0.1:5000 and try IDs like 1 (Luke Skywalker).

## Notes
- SWAPI base URL: https://swapi.py4e.com/api
- Character endpoint: /people/<id>
- Some IDs are missing; the app shows an error message when not found.
