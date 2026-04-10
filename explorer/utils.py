"""
utils.py — API integration logic for fetching tourist attractions.

Uses only FREE services with NO API key required:
  - Nominatim  (OpenStreetMap) — Geocoding
  - Wikipedia Geo Search API   — Nearby notable places
  - Wikipedia API              — Place details + thumbnail images
"""

import requests
import logging
from django.conf import settings

logger = logging.getLogger(__name__)

NOMINATIM_URL  = "https://nominatim.openstreetmap.org/search"
WIKIPEDIA_API  = "https://en.wikipedia.org/w/api.php"

# User-Agent required by Nominatim policy; Wikipedia is more relaxed but good to include
HEADERS = {
    "User-Agent": "TouristGuideApp/1.0 (Student Project)"
}

FALLBACK_IMAGES = [
    "https://images.unsplash.com/photo-1506905925346-21bda4d32df4?w=600&q=80",
    "https://images.unsplash.com/photo-1476514525535-07fb3b4ae5f1?w=600&q=80",
    "https://images.unsplash.com/photo-1530521954074-e64f6810b32d?w=600&q=80",
    "https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?w=600&q=80",
    "https://images.unsplash.com/photo-1519677100203-a0e668c92439?w=600&q=80",
    "https://images.unsplash.com/photo-1501594907352-04cda38ebc29?w=600&q=80",
    "https://images.unsplash.com/photo-1548013146-72479768bada?w=600&q=80",
    "https://images.unsplash.com/photo-1464822759023-fed622ff2c3b?w=600&q=80",
    "https://images.unsplash.com/photo-1455156218388-5e61b526818b?w=600&q=80",
    "https://images.unsplash.com/photo-1558618666-fcd25c85cd64?w=600&q=80",
    "https://images.unsplash.com/photo-1513635269975-59663e0ac1ad?w=600&q=80",
    "https://images.unsplash.com/photo-1542601906897-4264d7ef40ca?w=600&q=80",
]


# ---------------------------------------------------------------------------
# Geocoding via Nominatim
# ---------------------------------------------------------------------------

def geocode_location(location: str) -> dict | None:
    """
    Convert a location name to (lat, lon) using Nominatim.
    Returns {'lat', 'lon', 'name', 'country'} or None.
    """
    try:
        params = {
            "q": location,
            "format": "json",
            "limit": 1,
            "addressdetails": 1,
        }
        res = requests.get(NOMINATIM_URL, params=params, headers=HEADERS, timeout=10)
        res.raise_for_status()
        data = res.json()

        if not data:
            logger.warning(f"Nominatim returned no results for: {location}")
            return None

        result  = data[0]
        address = result.get("address", {})
        return {
            "lat":     float(result["lat"]),
            "lon":     float(result["lon"]),
            "name":    result.get("display_name", location),
            "country": address.get("country", ""),
        }

    except requests.exceptions.ConnectionError:
        raise ConnectionError("Could not reach the geocoding service. Check your internet connection.")
    except requests.exceptions.Timeout:
        raise TimeoutError("Geocoding request timed out. Please try again.")
    except requests.exceptions.HTTPError as e:
        raise RuntimeError(f"Geocoding HTTP error: {e.response.status_code}")


# ---------------------------------------------------------------------------
# Wikipedia Geo Search — find notable places near coordinates
# ---------------------------------------------------------------------------

def fetch_nearby_places(lat: float, lon: float, radius: int = 10000, limit: int = 20) -> list:
    """
    Use Wikipedia's GeoSearch to find notable pages near (lat, lon).
    Returns a list of dicts with pageid, title, lat, lon, dist.
    """
    params = {
        "action":   "query",
        "list":     "geosearch",
        "gscoord":  f"{lat}|{lon}",
        "gsradius": min(radius, 10000),   # Wikipedia max is 10,000 m
        "gslimit":  limit,
        "format":   "json",
    }
    try:
        res = requests.get(WIKIPEDIA_API, params=params, headers=HEADERS, timeout=10)
        res.raise_for_status()
        data = res.json()
        return data.get("query", {}).get("geosearch", [])
    except requests.exceptions.RequestException as e:
        logger.error(f"Wikipedia GeoSearch error: {e}")
        return []


# ---------------------------------------------------------------------------
# Wikipedia Page Details — get extract + thumbnail for a list of pageids
# ---------------------------------------------------------------------------

def fetch_place_details_bulk(page_ids: list[int]) -> dict:
    """
    Fetch extracts + thumbnail images for multiple Wikipedia pages in one call.
    Returns {pageid: {...}} dict.
    """
    if not page_ids:
        return {}

    params = {
        "action":      "query",
        "pageids":     "|".join(str(pid) for pid in page_ids),
        "prop":        "extracts|pageimages|info",
        "exintro":     1,          # introduction section only
        "explaintext": 1,          # plain text (no HTML)
        "exsentences": 3,          # max 3 sentences
        "piprop":      "thumbnail",
        "pithumbsize": 600,
        "inprop":      "url",
        "format":      "json",
    }
    try:
        res = requests.get(WIKIPEDIA_API, params=params, headers=HEADERS, timeout=10)
        res.raise_for_status()
        return res.json().get("query", {}).get("pages", {})
    except requests.exceptions.RequestException as e:
        logger.error(f"Wikipedia details error: {e}")
        return {}


# ---------------------------------------------------------------------------
# Build attraction dict from Wikipedia data
# ---------------------------------------------------------------------------

def _build_attraction(geo_entry: dict, page_detail: dict, index: int) -> dict:
    """
    Combine a GeoSearch result with its Wikipedia page details
    into a clean attraction dict compatible with the existing templates.
    """
    name = page_detail.get("title") or geo_entry.get("title") or "Unnamed Attraction"

    # Extract: up to 3 sentences, trimmed to 300 chars
    description = page_detail.get("extract") or "A notable place of interest near this location."
    if len(description) > 300:
        description = description[:297] + "..."

    # Thumbnail from Wikipedia, else fallback
    thumb = page_detail.get("thumbnail", {})
    image = thumb.get("source") or FALLBACK_IMAGES[index % len(FALLBACK_IMAGES)]

    # Coordinates come from the GeoSearch entry
    lat = geo_entry.get("lat")
    lon = geo_entry.get("lon")

    # Wikipedia canonical URL
    full_url = page_detail.get("fullurl", "")
    wiki_url  = full_url or f"https://en.wikipedia.org/wiki/{name.replace(' ', '_')}"

    # Distance from search centre (in metres)
    dist = geo_entry.get("dist", 0)
    dist_km = f"{dist/1000:.1f} km from centre" if dist else ""

    return {
        "name":        name,
        "description": description,
        "image":       image,
        "address":     dist_km or "Nearby attraction",
        "latitude":    lat,
        "longitude":   lon,
        "wiki_url":    wiki_url,
        "otm_url":     wiki_url,    # same key for template compatibility
        "kinds":       "Tourist Attraction",
        "rating":      "",
        "is_open_now": None,
    }


# ---------------------------------------------------------------------------
# Main public function
# ---------------------------------------------------------------------------

def get_attractions(location: str) -> list:
    """
    Given a location string, return up to MAX_RESULTS tourist attractions
    sourced from Wikipedia's GeoSearch API (free, no key, always available).
    """
    max_results = getattr(settings, 'MAX_RESULTS', 12)

    # Step 1: Geocode
    geo = geocode_location(location)
    if geo is None:
        return []

    # Step 2: GeoSearch — get nearby Wikipedia page stubs
    geo_entries = fetch_nearby_places(
        lat=geo["lat"],
        lon=geo["lon"],
        radius=10000,
        limit=max_results * 2,
    )

    if not geo_entries:
        return []

    # Step 3: Bulk-fetch page details (single API call for all pages)
    page_ids = [entry["pageid"] for entry in geo_entries if "pageid" in entry]
    pages    = fetch_place_details_bulk(page_ids[:max_results * 2])

    # Step 4: Build attraction list
    attractions = []
    seen_names  = set()

    for i, entry in enumerate(geo_entries):
        pageid  = entry.get("pageid")
        page    = pages.get(str(pageid), {})
        if not page:
            continue

        attraction = _build_attraction(entry, page, i)

        # Deduplicate by name
        key = attraction["name"].lower().strip()
        if key in seen_names:
            continue
        seen_names.add(key)

        attractions.append(attraction)
        if len(attractions) >= max_results:
            break

    return attractions
