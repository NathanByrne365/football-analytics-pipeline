import json
import os
import time
from datetime import datetime

import truststore
truststore.inject_into_ssl()

import requests

from config import API_KEY, BASE_URL, HEADERS, COMPETITION, SEASONS, RAW_DIR


def extract_matches(season):
    """Pull all matches for a given season."""
    url = f"{BASE_URL}/competitions/{COMPETITION}/matches?season={season}"
    response = requests.get(url, headers=HEADERS)
    response.raise_for_status()  # Raises an error if the request failed (4xx/5xx)
    return response.json()


def extract_teams(season):
    """Pull all teams for a given season."""
    url = f"{BASE_URL}/competitions/{COMPETITION}/teams?season={season}"
    response = requests.get(url, headers=HEADERS)
    response.raise_for_status()
    return response.json()


def extract_standings():
    """Pull current season standings."""
    url = f"{BASE_URL}/competitions/{COMPETITION}/standings"
    response = requests.get(url, headers=HEADERS)
    response.raise_for_status()
    return response.json()


def extract_scorers():
    """Pull current season top scorers."""
    url = f"{BASE_URL}/competitions/{COMPETITION}/scorers"
    response = requests.get(url, headers=HEADERS)
    response.raise_for_status()
    return response.json()


def save_raw(data, name):
    """Save raw JSON to data/raw/ with a timestamp."""
    os.makedirs(RAW_DIR, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"{RAW_DIR}/{name}_{timestamp}.json"
    with open(filename, "w") as f:
        json.dump(data, f, indent=2)
    print(f"  Saved: {filename}")
    return filename


def run_extraction():
    """Run the full extraction."""
    print("=" * 50)
    print("EXTRACTION STARTED")
    print("=" * 50)

    # Extract matches for each season
    for season in SEASONS:
        print(f"\nPulling matches for {season}/{season+1} season...")
        data = extract_matches(season)
        save_raw(data, f"matches_{season}")
        # Respect the rate limit: 10 requests/minute on free tier
        # We sleep 6 seconds between requests to stay well under
        time.sleep(6)

    # Extract teams for each season
    for season in SEASONS:
        print(f"\nPulling teams for {season}/{season+1} season...")
        data = extract_teams(season)
        save_raw(data, f"teams_{season}")
        time.sleep(6)

    # Extract current standings
    print("\nPulling current standings...")
    data = extract_standings()
    save_raw(data, "standings_current")
    time.sleep(6)

    # Extract current top scorers
    print("\nPulling current top scorers...")
    data = extract_scorers()
    save_raw(data, "scorers_current")

    print("\n" + "=" * 50)
    print("EXTRACTION COMPLETE")
    print("=" * 50)


if __name__ == "__main__":
    run_extraction()
