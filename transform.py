import glob
import json
import os

import pandas as pd

from config import RAW_DIR, CURATED_DIR, SEASONS


def load_latest_raw(pattern):
    """Find the most recent raw file matching a pattern.

    glob.glob finds all files matching a wildcard pattern.
    We sort by filename (which includes a timestamp) and take the last one.
    """
    files = sorted(glob.glob(f"{RAW_DIR}/{pattern}"))
    if not files:
        raise FileNotFoundError(f"No raw files found matching {pattern}")
    latest = files[-1]
    print(f"  Reading: {latest}")
    with open(latest, "r") as f:
        return json.load(f)


def transform_matches():
    """Transform raw match JSON into a flat DataFrame."""
    print("\nTransforming matches...")

    all_matches = []

    # Load matches for each season
    for season in SEASONS:
        data = load_latest_raw(f"matches_{season}_*.json")

        for match in data["matches"]:
            # Flatten the nested JSON into a single-level dictionary
            flat = {
                "match_id": match["id"],
                "season": f"{season}/{season+1}",
                "season_start_year": season,
                "matchday": match["matchday"],
                "utc_date": match["utcDate"],
                "status": match["status"],

                # Home team — dig into the nested object
                "home_team_id": match["homeTeam"]["id"],
                "home_team_name": match["homeTeam"]["name"],

                # Away team
                "away_team_id": match["awayTeam"]["id"],
                "away_team_name": match["awayTeam"]["name"],

                # Score — nested two levels deep (score.fullTime.home)
                "home_score": match["score"]["fullTime"]["home"],
                "away_score": match["score"]["fullTime"]["away"],
                "winner": match["score"]["winner"],

                # Half-time score
                "ht_home_score": match["score"]["halfTime"]["home"],
                "ht_away_score": match["score"]["halfTime"]["away"],
            }
            all_matches.append(flat)

    df = pd.DataFrame(all_matches)

    # Parse the date string into a proper datetime
    df["utc_date"] = pd.to_datetime(df["utc_date"])

    # Derive new columns — this is the value-add of the transform step
    df["match_date"] = df["utc_date"].dt.date
    df["match_month"] = df["utc_date"].dt.to_period("M").astype(str)
    df["day_of_week"] = df["utc_date"].dt.day_name()
    df["kick_off_hour"] = df["utc_date"].dt.hour

    # Calculate total goals (only for finished matches)
    df["total_goals"] = df["home_score"] + df["away_score"]

    # Goal difference from home team's perspective
    df["home_goal_diff"] = df["home_score"] - df["away_score"]

    # Result category (useful for aggregations)
    df["result"] = df["winner"].map({
        "HOME_TEAM": "Home Win",
        "AWAY_TEAM": "Away Win",
        "DRAW": "Draw",
        None: None  # For unplayed matches
    })

    # Filter to only finished matches for our curated output
    finished = df[df["status"] == "FINISHED"].copy()

    print(f"  Total matches loaded: {len(df)}")
    print(f"  Finished matches: {len(finished)}")
    print(f"  Seasons: {sorted(df['season'].unique())}")

    return finished


def transform_teams():
    """Transform raw team JSON into a flat DataFrame."""
    print("\nTransforming teams...")

    all_teams = []
    seen_ids = set()  # Track team IDs to avoid duplicates across seasons

    for season in SEASONS:
        data = load_latest_raw(f"teams_{season}_*.json")

        for team in data["teams"]:
            # A team can appear in multiple seasons — we want one row per team
            # with the most recent season's data
            if team["id"] in seen_ids:
                continue
            seen_ids.add(team["id"])

            flat = {
                "team_id": team["id"],
                "team_name": team["name"],
                "short_name": team.get("shortName", ""),
                "tla": team.get("tla", ""),  # Three-letter abbreviation
                "venue": team.get("venue", ""),
                "founded": team.get("founded"),
                "club_colors": team.get("clubColors", ""),
                "website": team.get("website", ""),
            }
            all_teams.append(flat)

    df = pd.DataFrame(all_teams)
    print(f"  Unique teams: {len(df)}")

    return df


def transform_standings():
    """Transform standings JSON into a flat DataFrame."""
    print("\nTransforming standings...")

    data = load_latest_raw("standings_current_*.json")

    rows = []
    for standing in data["standings"]:
        # The API returns three tables: TOTAL, HOME, AWAY
        # We only want TOTAL for our main table
        if standing["type"] != "TOTAL":
            continue

        for entry in standing["table"]:
            flat = {
                "position": entry["position"],
                "team_id": entry["team"]["id"],
                "team_name": entry["team"]["name"],
                "played": entry["playedGames"],
                "won": entry["won"],
                "draw": entry["draw"],
                "lost": entry["lost"],
                "goals_for": entry["goalsFor"],
                "goals_against": entry["goalsAgainst"],
                "goal_difference": entry["goalDifference"],
                "points": entry["points"],
            }
            rows.append(flat)

    df = pd.DataFrame(rows)
    print(f"  Teams in standings: {len(df)}")

    return df


def transform_scorers():
    """Transform scorers JSON into a flat DataFrame."""
    print("\nTransforming scorers...")

    data = load_latest_raw("scorers_current_*.json")

    rows = []
    for scorer in data["scorers"]:
        flat = {
            "player_id": scorer["player"]["id"],
            "player_name": scorer["player"]["name"],
            "team_id": scorer["team"]["id"],
            "team_name": scorer["team"]["name"],
            "goals": scorer.get("goals", 0),
            "assists": scorer.get("assists", 0),
            "penalties": scorer.get("penalties", 0),
            "played_matches": scorer.get("playedMatches", 0),
        }
        rows.append(flat)

    df = pd.DataFrame(rows)

    # Derive goals-per-match ratio
    df["goals_per_match"] = (df["goals"] / df["played_matches"]).round(2)

    print(f"  Scorers: {len(df)}")

    return df


def save_curated(df, name):
    """Save a DataFrame as a Parquet file in data/curated/."""
    os.makedirs(CURATED_DIR, exist_ok=True)
    path = f"{CURATED_DIR}/{name}.parquet"
    df.to_parquet(path, index=False)
    print(f"  Saved: {path} ({len(df)} rows)")


def run_transforms():
    """Run all transforms and save curated outputs."""
    print("=" * 50)
    print("TRANSFORM STARTED")
    print("=" * 50)

    matches = transform_matches()
    save_curated(matches, "matches")

    teams = transform_teams()
    save_curated(teams, "teams")

    standings = transform_standings()
    save_curated(standings, "standings")

    scorers = transform_scorers()
    save_curated(scorers, "scorers")

    print("\n" + "=" * 50)
    print("TRANSFORM COMPLETE")
    print("=" * 50)


if __name__ == "__main__":
    run_transforms()
