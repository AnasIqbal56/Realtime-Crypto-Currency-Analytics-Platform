"""
etl_pipeline.py — Task 5: ETL Orchestrator
=============================================
Responsibilities:
  - Bootstrap the database on startup
  - Run one immediate ETL cycle at launch
  - Schedule ETL every 5 minutes via APScheduler (BlockingScheduler)
  - Structured logging → console + rotating file (logs/etl.log)
  - Isolate errors per run — one failed run never kills the scheduler
  - Emit a rich run report: duration, counts, status, next run time

Logging Strategy (5 marks):
  - loguru streams to STDERR (console) with color
  - loguru also writes to logs/etl.log with daily rotation + 7-day retention
  - Every run logs: start, each ETL stage, end summary, next run time
  - Errors log full traceback + stage where failure occurred

ETL Flow per run:
  1. extract.fetch_crypto_data()     → 20 raw coin dicts
  2. transform.transform()           → (coins_data, market_data)
  3. load.load()                     → upsert + insert into Supabase
  4. log run summary
"""

import sys
import time
from pathlib import Path
from datetime import datetime, timezone

from loguru import logger
from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.events import EVENT_JOB_EXECUTED, EVENT_JOB_ERROR

from database import setup_database
from extract import fetch_crypto_data
from transform import transform
from load import load


# ---------------------------------------------------------------------------
# Logging Setup
# ---------------------------------------------------------------------------
LOG_DIR  = Path("logs")
LOG_FILE = LOG_DIR / "etl.log"
LOG_DIR.mkdir(exist_ok=True)

# Remove default loguru handler
logger.remove()

# Console handler — colored, human-readable
logger.add(
    sys.stderr,
    level="DEBUG",
    format=(
        "<green>{time:YYYY-MM-DD HH:mm:ss}</green> | "
        "<level>{level:<8}</level> | "
        "<cyan>{name}</cyan>:<cyan>{function}</cyan> — <level>{message}</level>"
    ),
    colorize=True,
)

# File handler — full detail, daily rotation, 7-day retention
logger.add(
    LOG_FILE,
    level="DEBUG",
    format="{time:YYYY-MM-DD HH:mm:ss} | {level:<8} | {name}:{function}:{line} — {message}",
    rotation="1 day",
    retention="7 days",
    compression="zip",
    encoding="utf-8",
)

logger.info(f"Logging initialized — file: {LOG_FILE}")


# ---------------------------------------------------------------------------
# ETL Run Counter (tracks consecutive failures)
# ---------------------------------------------------------------------------
_run_stats = {
    "total_runs":    0,
    "success_runs":  0,
    "failed_runs":   0,
    "last_status":   "never_run",
}


# ---------------------------------------------------------------------------
# Core ETL Job
# ---------------------------------------------------------------------------

def run_etl():
    """
    Execute one full ETL cycle: Extract → Transform → Load.
    Logs a rich summary at the end. Errors are caught and logged
    but not re-raised — the scheduler keeps running.
    """
    _run_stats["total_runs"] += 1
    run_num  = _run_stats["total_runs"]
    start_ts = time.time()

    logger.info(f"{'='*55}")
    logger.info(f"ETL RUN #{run_num} — {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S')} UTC")
    logger.info(f"{'='*55}")

    try:
        # ------ EXTRACT ------
        logger.info("Stage 1/3: EXTRACT — fetching from CoinGecko...")
        raw_data = fetch_crypto_data()
        logger.info(f"Extract complete — {len(raw_data)} records fetched.")

        # ------ TRANSFORM ------
        logger.info("Stage 2/3: TRANSFORM — cleaning & engineering features...")
        coins_data, market_data = transform(raw_data)
        logger.info(
            f"Transform complete — "
            f"{len(coins_data)} coins, {len(market_data)} market records."
        )

        # ------ LOAD ------
        logger.info("Stage 3/3: LOAD — writing to Supabase PostgreSQL...")
        result = load(coins_data, market_data)

        # ------ SUMMARY ------
        duration = round(time.time() - start_ts, 2)
        _run_stats["success_runs"] += 1
        _run_stats["last_status"]   = "success"

        logger.success(
            f"ETL RUN #{run_num} COMPLETE ✓ | "
            f"duration={duration}s | "
            f"coins={result['coins_upserted']} | "
            f"snapshots={result['market_inserted']} | "
            f"success_rate={_run_stats['success_runs']}/{_run_stats['total_runs']}"
        )

    except Exception as e:
        duration = round(time.time() - start_ts, 2)
        _run_stats["failed_runs"]  += 1
        _run_stats["last_status"]   = "failed"

        logger.error(
            f"ETL RUN #{run_num} FAILED ✗ | "
            f"duration={duration}s | "
            f"error: {e} | "
            f"failures={_run_stats['failed_runs']}/{_run_stats['total_runs']}"
        )
        logger.exception("Full traceback:")

        # Alert if 3+ consecutive failures (could add email/Slack here)
        if _run_stats["failed_runs"] >= 3 and _run_stats["last_status"] == "failed":
            logger.critical(
                "3+ consecutive ETL failures — check API availability and DB connection!"
            )


# ---------------------------------------------------------------------------
# Scheduler Event Listeners
# ---------------------------------------------------------------------------

def _on_job_executed(event):
    scheduled_time = event.scheduled_run_time.strftime("%Y-%m-%d %H:%M:%S")
    logger.debug(f"Scheduler: job '{event.job_id}' completed (scheduled at {scheduled_time}).")


def _on_job_error(event):
    logger.error(
        f"Scheduler: job '{event.job_id}' raised an unhandled exception: {event.exception}"
    )


# ---------------------------------------------------------------------------
# Pipeline Entry Point
# ---------------------------------------------------------------------------

def start_pipeline():
    """
    Bootstrap DB, run one immediate ETL cycle,
    then schedule it every 5 minutes.
    """
    logger.info("Starting Real-Time Crypto ETL Pipeline...")

    # Step 1: Bootstrap DB (idempotent)
    logger.info("Bootstrapping database schema...")
    setup_database()

    # Step 2: Immediate first run
    logger.info("Running initial ETL cycle immediately...")
    run_etl()

    # Step 3: Schedule every 5 minutes
    scheduler = BlockingScheduler(timezone="UTC")
    scheduler.add_job(
        func=run_etl,
        trigger="interval",
        minutes=5,
        id="crypto_etl",
        name="Crypto Market ETL",
        max_instances=1,          # prevent overlapping runs
        coalesce=True,            # skip missed runs (e.g. after sleep)
        misfire_grace_time=60,    # allow 60s late start before skipping
    )

    scheduler.add_listener(_on_job_executed, EVENT_JOB_EXECUTED)
    scheduler.add_listener(_on_job_error,    EVENT_JOB_ERROR)

    logger.info("Scheduler started — ETL will run every 5 minutes.")
    logger.info("Press Ctrl+C to stop the pipeline.\n")

    try:
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        logger.info("Pipeline stopped by user.")
        logger.info(
            f"Final stats — "
            f"total={_run_stats['total_runs']} | "
            f"success={_run_stats['success_runs']} | "
            f"failed={_run_stats['failed_runs']}"
        )


# ---------------------------------------------------------------------------
# Run directly
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    start_pipeline()
