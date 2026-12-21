import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# API configuration
API_KEY = os.getenv("FOOTBALL_API_KEY")
BASE_URL = "https://api.football-data.org/v4"
HEADERS = {"X-Auth-Token": API_KEY}

# Competitions we're pulling (free tier)
# PL = Premier League, code used by the API
COMPETITION = "PL"

# Seasons to extract (the API uses the start year of the season)
# e.g. 2024 = the 2024-25 season
SEASONS = [2021, 2022, 2023, 2024]

# File paths
RAW_DIR = "data/raw"
CURATED_DIR = "data/curated"
DB_PATH = "data/football.db"
