"""Downloads a county's outline from OpenStreetMap. Used by the Setup Map wizard's county step."""

import geojson
import requests


def fetch_county_geojson(county_name, state_name, country_name="USA"):
    """Fetch a county boundary polygon from OpenStreetMap via Nominatim; returns FeatureCollection."""
    # Nominatim requires an identifying User-Agent (usage policy).
    user_agent = "NaloxBoxMapTemplate/1.1 (https://github.com/; setup-wizard; local-county-map)"
    session = requests.Session()
    session.headers.update({
        "User-Agent": user_agent,
        "Accept": "application/json",
        "Accept-Language": "en-US,en;q=0.9",
    })

    query = f"{county_name}, {state_name}, {country_name}"
    nominatim_url = "https://nominatim.openstreetmap.org/search"
    attempts = [
        {
            "county": county_name,
            "state": state_name,
            "country": country_name,
            "format": "json",
            "addressdetails": 1,
            "limit": 1,
            "polygon_geojson": 1,
        },
        {
            "q": query,
            "format": "json",
            "addressdetails": 1,
            "limit": 1,
            "polygon_geojson": 1,
        },
    ]

    last_error = None
    results = []
    for params in attempts:
        try:
            r = session.get(nominatim_url, params=params, timeout=30)
            r.raise_for_status()
            results = r.json()
            if results and results[0].get("geojson"):
                break
        except Exception as exc:
            last_error = exc
            results = []

    if not results or not results[0].get("geojson"):
        detail = f" ({last_error})" if last_error else ""
        raise ValueError(
            "Could not obtain county polygon. Check the county/state spelling and try again in a minute."
            + detail
        )

    geometry = results[0]["geojson"]
    feature = geojson.Feature(geometry=geometry, properties={"name": query, "source": "nominatim"})
    return geojson.FeatureCollection([feature])


def write_geojson(file_path, feature_collection):
    with open(file_path, "w", encoding="utf-8") as f:
        geojson.dump(feature_collection, f)
