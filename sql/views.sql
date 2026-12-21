-- League table calculated from match results
-- Works across all seasons, not just the current one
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
FROM combined;

-- Monthly goal trends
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
ORDER BY match_month;

-- Home advantage analysis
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
GROUP BY season_start_year;
