# Football Analytics Pipeline

End-to-end data pipeline that extracts Premier League match data from the
[football-data.org](https://www.football-data.org/) API, transforms and
validates it, loads it into a star schema, and visualises it in Power BI.

![Architecture](images/architecture.png)

## What it does

- **Extracts** match results, team info, standings, and top scorers across
  2 seasons (2023/24 – 2024/25) from a REST API
- **Transforms** nested JSON into flat, typed Parquet files with derived
  columns (result category, goals per match, match month, day of week)
- **Validates** output with 16 data quality checks (null checks, uniqueness,
  range checks, row count thresholds)
- **Loads** into a SQLite star schema (fact_matches, dim_teams, dim_seasons)
  with SQL views for league tables, monthly goal trends, and home advantage
  analysis
- **Visualises** in a 3-page Power BI report

## Tech stack

| Layer | Technology |
|-------|------------|
| Extraction | Python, requests, REST API |
| Transformation | pandas, pyarrow |
| Storage | Parquet (curated), JSON (raw), SQLite (warehouse) |
| Quality | Custom Python checks (null, unique, range, row count) |
| Orchestration | CLI pipeline with argparse, logging |
| Visualisation | Power BI |

## Pipeline architecture

Follows the **medallion pattern** (raw → curated → consumption):

1. `extract.py` — pulls data from football-data.org API, saves raw JSON
2. `transform.py` — flattens JSON, derives columns, outputs Parquet
3. `quality.py` — validates curated data (16 checks)
4. `load.py` — loads into SQLite star schema with analytics views
5. `pipeline.py` — orchestrates all steps with logging and CLI flags

## Data model

**Star schema:**
- `fact_matches` — 760 rows, one per completed match
- `dim_teams` — 23 teams across 2 seasons
- `dim_seasons` — 2 seasons
- `standings` — current season snapshot (20 rows)
- `scorers` — current season top scorers (10 rows)

**SQL views:**
- `v_league_table` — calculated league table from match results
  (with RANK window function)
- `v_monthly_goals` — goal trends aggregated by month
- `v_home_advantage` — home win % and average goals by season

## Dashboard

| Page | What it shows |
|------|---------------|
| League Overview | KPI cards, results distribution, goal trends, standings |
| Team Deep Dive | Team-level stats with slicer, goals scored vs conceded, W/D/L matrix |
| Season Trends | Home advantage over time, GF vs GA scatter, top scorers, day-of-week analysis |

![League Overview](images/dashboard_page1.png)
![Team Deep Dive](images/dashboard_page2.png)
![Season Trends](images/dashboard_page3.png)

## Quick start

```bash
# Clone and set up
git clone https://github.com/NathanByrne365/football-analytics-pipeline.git
cd football-analytics-pipeline
python -m venv venv
source venv/Scripts/activate
pip install -r requirements.txt

# Add your API key
echo "FOOTBALL_API_KEY=your_key_here" > .env

# Run the full pipeline
python pipeline.py

# Or skip extraction if you already have raw data
python pipeline.py --skip-extract
```

## Key findings

- **Home advantage is declining**: 46.1% home win rate in 2023/24 → 40.8% in 2024/25
- **Midweek matches produce more goals**: Wednesday averages 3.24 goals/match vs Saturday's 3.10
- **February is the highest-scoring month**: 3.76 avg goals/match in Feb 2024
- **Goal output dropped season-on-season**: 3.28 avg in 2023/24 → 2.93 in 2024/25
