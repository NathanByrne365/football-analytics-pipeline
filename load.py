import sqlite3
import pandas as pd

from config import CURATED_DIR, DB_PATH


def create_database():
    """Create SQLite database with star schema tables."""
    print("\nCreating database schema...")

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # Drop existing tables (idempotent — safe to re-run)
    cursor.execute("DROP TABLE IF EXISTS fact_matches")
    cursor.execute("DROP TABLE IF EXISTS dim_teams")
    cursor.execute("DROP TABLE IF EXISTS dim_seasons")
    cursor.execute("DROP TABLE IF EXISTS standings")
    cursor.execute("DROP TABLE IF EXISTS scorers")

    # Dimension: Teams
    cursor.execute("""
        CREATE TABLE dim_teams (
            team_id     INTEGER PRIMARY KEY,
            team_name   TEXT NOT NULL,
            short_name  TEXT,
            tla         TEXT,
            venue       TEXT,
            founded     INTEGER,
            club_colors TEXT,
            website     TEXT
        )
    """)

    # Dimension: Seasons
    cursor.execute("""
        CREATE TABLE dim_seasons (
            season_start_year  INTEGER PRIMARY KEY,
            season_label       TEXT NOT NULL
        )
    """)

    # Fact: Matches
    cursor.execute("""
        CREATE TABLE fact_matches (
            match_id        INTEGER PRIMARY KEY,
            season_start_year INTEGER NOT NULL,
            matchday        INTEGER,
            match_date      TEXT,
            match_month     TEXT,
            day_of_week     TEXT,
            kick_off_hour   INTEGER,
            home_team_id    INTEGER NOT NULL,
            away_team_id    INTEGER NOT NULL,
            home_score      INTEGER,
            away_score      INTEGER,
            ht_home_score   INTEGER,
            ht_away_score   INTEGER,
            total_goals     INTEGER,
            home_goal_diff  INTEGER,
            result          TEXT,
            winner          TEXT,
            FOREIGN KEY (home_team_id) REFERENCES dim_teams(team_id),
            FOREIGN KEY (away_team_id) REFERENCES dim_teams(team_id),
            FOREIGN KEY (season_start_year) REFERENCES dim_seasons(season_start_year)
        )
    """)

    # Standings (snapshot — not a fact/dim, just a useful reference)
    cursor.execute("""
        CREATE TABLE standings (
            position       INTEGER,
            team_id        INTEGER,
            team_name      TEXT,
            played         INTEGER,
            won            INTEGER,
            draw           INTEGER,
            lost           INTEGER,
            goals_for      INTEGER,
            goals_against  INTEGER,
            goal_difference INTEGER,
            points         INTEGER
        )
    """)

    # Scorers (snapshot)
    cursor.execute("""
        CREATE TABLE scorers (
            player_id       INTEGER,
            player_name     TEXT,
            team_id         INTEGER,
            team_name       TEXT,
            goals           INTEGER,
            assists         INTEGER,
            penalties       INTEGER,
            played_matches  INTEGER,
            goals_per_match REAL
        )
    """)

    conn.commit()
    conn.close()
    print("  Schema created.")


def load_data():
    """Load curated Parquet files into SQLite."""
    print("\nLoading data...")

    conn = sqlite3.connect(DB_PATH)

    # Load teams
    teams = pd.read_parquet(f"{CURATED_DIR}/teams.parquet")
    teams.to_sql("dim_teams", conn, if_exists="replace", index=False)
    print(f"  dim_teams: {len(teams)} rows")

    # Build and load seasons dimension from the matches data
    matches = pd.read_parquet(f"{CURATED_DIR}/matches.parquet")
    seasons = matches[["season_start_year"]].drop_duplicates().copy()
    seasons["season_label"] = seasons["season_start_year"].apply(
        lambda y: f"{y}/{y+1}"
    )
    seasons.to_sql("dim_seasons", conn, if_exists="replace", index=False)
    print(f"  dim_seasons: {len(seasons)} rows")

    # Load fact_matches (drop columns that don't belong in the fact table)
    fact_cols = [
        "match_id", "season_start_year", "matchday", "match_date",
        "match_month", "day_of_week", "kick_off_hour",
        "home_team_id", "away_team_id",
        "home_score", "away_score", "ht_home_score", "ht_away_score",
        "total_goals", "home_goal_diff", "result", "winner"
    ]
    matches[fact_cols].to_sql("fact_matches", conn, if_exists="replace", index=False)
    print(f"  fact_matches: {len(matches)} rows")

    # Load standings
    standings = pd.read_parquet(f"{CURATED_DIR}/standings.parquet")
    standings.to_sql("standings", conn, if_exists="replace", index=False)
    print(f"  standings: {len(standings)} rows")

    # Load scorers
    scorers = pd.read_parquet(f"{CURATED_DIR}/scorers.parquet")
    scorers.to_sql("scorers", conn, if_exists="replace", index=False)
    print(f"  scorers: {len(scorers)} rows")

    conn.close()


def create_views():
    """Create SQL views for common analytics queries."""
    print("\nCreating views...")

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # View 1: League table calculated from match results
    # This is more useful than the standings snapshot because
    # it works across all seasons, not just the current one
    cursor.execute("""
        CREATE VIEW IF NOT EXISTS v_league_table AS
        WITH home AS (
            SELECT
                season_start_year,
                home_team_id AS team_id,
                COUNT(*) AS played,
                SUM(CASE WHEN result = 'Home Win' THEN 1 ELSE 0 END) AS won,
                SUM(CASE WHEN result = 'Draw' THEN 1 ELSE 0 END) AS draw,
                SUM(CASE WHEN result = 'Away Win' THEN 1 ELSE 0 END) AS lost,
                SUM(home_score) AS goals_for,
                SUM(away_score) AS goals_against
            FROM fact_matches
            GROUP BY season_start_year, home_team_id
        ),
        away AS (
            SELECT
                season_start_year,
                away_team_id AS team_id,
                COUNT(*) AS played,
                SUM(CASE WHEN result = 'Away Win' THEN 1 ELSE 0 END) AS won,
                SUM(CASE WHEN result = 'Draw' THEN 1 ELSE 0 END) AS draw,
                SUM(CASE WHEN result = 'Home Win' THEN 1 ELSE 0 END) AS lost,
                SUM(away_score) AS goals_for,
                SUM(home_score) AS goals_against
            FROM fact_matches
            GROUP BY season_start_year, away_team_id
        ),
        combined AS (
            SELECT
                h.season_start_year,
                h.team_id,
                t.team_name,
                h.played + a.played AS played,
                h.won + a.won AS won,
                h.draw + a.draw AS draw,
                h.lost + a.lost AS lost,
                h.goals_for + a.goals_for AS goals_for,
                h.goals_against + a.goals_against AS goals_against,
                (h.goals_for + a.goals_for) - (h.goals_against + a.goals_against) AS goal_diff,
                (h.won + a.won) * 3 + (h.draw + a.draw) AS points
            FROM home h
            JOIN away a ON h.team_id = a.team_id AND h.season_start_year = a.season_start_year
            JOIN dim_teams t ON h.team_id = t.team_id
        )
        SELECT
            season_start_year,
            team_id,
            team_name,
            played, won, draw, lost,
            goals_for, goals_against, goal_diff, points,
            RANK() OVER (PARTITION BY season_start_year ORDER BY points DESC, goal_diff DESC) AS position
        FROM combined
    """)

    # View 2: Monthly goal trends
    cursor.execute("""
        CREATE VIEW IF NOT EXISTS v_monthly_goals AS
        SELECT
            match_month,
            COUNT(*) AS matches_played,
            SUM(total_goals) AS total_goals,
            ROUND(AVG(total_goals * 1.0), 2) AS avg_goals_per_match,
            SUM(CASE WHEN total_goals = 0 THEN 1 ELSE 0 END) AS goalless_draws,
            MAX(total_goals) AS highest_scoring_match
        FROM fact_matches
        GROUP BY match_month
        ORDER BY match_month
    """)

    # View 3: Home advantage analysis
    cursor.execute("""
        CREATE VIEW IF NOT EXISTS v_home_advantage AS
        SELECT
            season_start_year,
            COUNT(*) AS total_matches,
            SUM(CASE WHEN result = 'Home Win' THEN 1 ELSE 0 END) AS home_wins,
            SUM(CASE WHEN result = 'Away Win' THEN 1 ELSE 0 END) AS away_wins,
            SUM(CASE WHEN result = 'Draw' THEN 1 ELSE 0 END) AS draws,
            ROUND(SUM(CASE WHEN result = 'Home Win' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 1) AS home_win_pct,
            ROUND(AVG(home_score * 1.0), 2) AS avg_home_goals,
            ROUND(AVG(away_score * 1.0), 2) AS avg_away_goals
        FROM fact_matches
        GROUP BY season_start_year
    """)

    conn.commit()
    conn.close()
    print("  Views created: v_league_table, v_monthly_goals, v_home_advantage")


def run_load():
    """Run the full load process."""
    print("=" * 50)
    print("LOAD STARTED")
    print("=" * 50)

    create_database()
    load_data()
    create_views()

    print("\n" + "=" * 50)
    print("LOAD COMPLETE")
    print("=" * 50)


if __name__ == "__main__":
    run_load()
