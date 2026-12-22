import pandas as pd

from config import CURATED_DIR


class QualityCheckFailed(Exception):
    """Raised when a data quality check fails."""
    pass


def check_not_empty(df, name):
    """Fail if the DataFrame has zero rows."""
    if len(df) == 0:
        raise QualityCheckFailed(f"{name} is empty — expected rows but got 0")
    print(f"  [PASS] {name} has {len(df)} rows")


def check_no_nulls(df, columns, name):
    """Fail if specified columns contain null values."""
    for col in columns:
        null_count = df[col].isnull().sum()
        if null_count > 0:
            raise QualityCheckFailed(
                f"{name}.{col} has {null_count} nulls — expected 0"
            )
    print(f"  [PASS] {name} — no nulls in {columns}")


def check_unique(df, column, name):
    """Fail if a column that should be unique has duplicates."""
    dupe_count = df[column].duplicated().sum()
    if dupe_count > 0:
        raise QualityCheckFailed(
            f"{name}.{column} has {dupe_count} duplicates — expected unique values"
        )
    print(f"  [PASS] {name}.{column} is unique")


def check_range(df, column, min_val, max_val, name):
    """Fail if values fall outside an expected range."""
    actual_min = df[column].min()
    actual_max = df[column].max()
    if actual_min < min_val or actual_max > max_val:
        raise QualityCheckFailed(
            f"{name}.{column} range [{actual_min}, {actual_max}] "
            f"outside expected [{min_val}, {max_val}]"
        )
    print(f"  [PASS] {name}.{column} in range [{min_val}, {max_val}]")


def check_row_count(df, min_rows, name):
    """Fail if row count is suspiciously low."""
    if len(df) < min_rows:
        raise QualityCheckFailed(
            f"{name} has {len(df)} rows — expected at least {min_rows}"
        )
    print(f"  [PASS] {name} has {len(df)} rows (minimum: {min_rows})")


def run_quality_checks():
    """Run all data quality checks on curated data."""
    print("=" * 50)
    print("QUALITY CHECKS STARTED")
    print("=" * 50)

    passed = 0
    failed = 0

    # Load curated data
    matches = pd.read_parquet(f"{CURATED_DIR}/matches.parquet")
    teams = pd.read_parquet(f"{CURATED_DIR}/teams.parquet")
    standings = pd.read_parquet(f"{CURATED_DIR}/standings.parquet")
    scorers = pd.read_parquet(f"{CURATED_DIR}/scorers.parquet")

    checks = [
        # Matches checks
        lambda: check_not_empty(matches, "matches"),
        lambda: check_row_count(matches, 700, "matches"),
        lambda: check_unique(matches, "match_id", "matches"),
        lambda: check_no_nulls(matches, ["match_id", "home_team_id", "away_team_id", "home_score"], "matches"),
        lambda: check_range(matches, "home_score", 0, 15, "matches"),
        lambda: check_range(matches, "away_score", 0, 15, "matches"),
        lambda: check_range(matches, "matchday", 1, 38, "matches"),

        # Teams checks
        lambda: check_not_empty(teams, "teams"),
        lambda: check_unique(teams, "team_id", "teams"),
        lambda: check_no_nulls(teams, ["team_id", "team_name"], "teams"),

        # Standings checks
        lambda: check_not_empty(standings, "standings"),
        lambda: check_row_count(standings, 20, "standings"),
        lambda: check_range(standings, "position", 1, 20, "standings"),
        lambda: check_range(standings, "points", 0, 114, "standings"),

        # Scorers checks
        lambda: check_not_empty(scorers, "scorers"),
        lambda: check_range(scorers, "goals", 0, 40, "scorers"),
    ]

    for check in checks:
        try:
            check()
            passed += 1
        except QualityCheckFailed as e:
            print(f"  [FAIL] {e}")
            failed += 1

    print(f"\nResults: {passed} passed, {failed} failed")

    if failed > 0:
        raise QualityCheckFailed(f"{failed} quality checks failed — pipeline halted")

    print("\n" + "=" * 50)
    print("ALL QUALITY CHECKS PASSED")
    print("=" * 50)


if __name__ == "__main__":
    run_quality_checks()
