import argparse
import logging
import sys
from datetime import datetime

from extract import run_extraction
from transform import run_transforms
from quality import run_quality_checks
from load import run_load


def setup_logging(verbose=False):
    """Configure logging to both console and file."""
    log_level = logging.DEBUG if verbose else logging.INFO

    # Create a log file with timestamp
    log_file = f"pipeline_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"

    logging.basicConfig(
        level=log_level,
        format="%(asctime)s [%(levelname)s] %(message)s",
        handlers=[
            logging.StreamHandler(sys.stdout),      # Print to terminal
            logging.FileHandler(log_file),           # Write to file
        ]
    )
    return logging.getLogger(__name__)


def main():
    # Parse command-line arguments
    parser = argparse.ArgumentParser(
        description="Football Analytics Pipeline — ETL from API to SQLite"
    )
    parser.add_argument(
        "--skip-extract",
        action="store_true",
        help="Skip extraction (use existing raw data)"
    )
    parser.add_argument(
        "--skip-quality",
        action="store_true",
        help="Skip quality checks (not recommended)"
    )
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Enable verbose/debug logging"
    )
    args = parser.parse_args()

    logger = setup_logging(args.verbose)

    start_time = datetime.now()
    logger.info("Pipeline started")

    try:
        # Step 1: Extract
        if args.skip_extract:
            logger.info("Skipping extraction (--skip-extract flag)")
        else:
            logger.info("Step 1/4: Extraction")
            run_extraction()

        # Step 2: Transform
        logger.info("Step 2/4: Transform")
        run_transforms()

        # Step 3: Quality checks
        if args.skip_quality:
            logger.info("Skipping quality checks (--skip-quality flag)")
        else:
            logger.info("Step 3/4: Quality checks")
            run_quality_checks()

        # Step 4: Load
        logger.info("Step 4/4: Load")
        run_load()

        elapsed = (datetime.now() - start_time).total_seconds()
        logger.info(f"Pipeline completed successfully in {elapsed:.1f} seconds")

    except Exception as e:
        elapsed = (datetime.now() - start_time).total_seconds()
        logger.error(f"Pipeline FAILED after {elapsed:.1f} seconds: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
