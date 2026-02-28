"""
load.py — Task 4: Load Layer
==============================
Responsibilities:
  - Insert coin metadata into `coins` table using UPSERT
    (ON CONFLICT coin_id → UPDATE symbol, name, market_cap_rank, updated_at)
  - Insert price snapshots into `crypto_market` table (pure INSERT — time-series)
  - Both tables loaded in a SINGLE TRANSACTION — atomic commit or full rollback
  - Batch inserts via executemany for performance
  - Parameterized queries — SQL injection safe
  - Detailed logging: rows inserted, timing, errors

Design Decisions:
  - coins UPSERT   : coin metadata evolves (rank/name changes) — we keep it current
  - crypto_market  : every ETL run → new row (time-series history, never overwrite)
  - Single TX      : if market insert fails, coins changes also rollback (consistency)
  - executemany    : single round-trip for all 20 rows — much faster than row-by-row
"""

import time
from loguru import logger
from database import get_connection, release_connection


# ---------------------------------------------------------------------------
# SQL Statements
# ---------------------------------------------------------------------------

# UPSERT coins: update metadata if coin already exists
UPSERT_COINS_SQL = """
INSERT INTO coins (coin_id, symbol, name, market_cap_rank)
VALUES (%s, %s, %s, %s)
ON CONFLICT (coin_id)
DO UPDATE SET
    symbol          = EXCLUDED.symbol,
    name            = EXCLUDED.name,
    market_cap_rank = EXCLUDED.market_cap_rank,
    updated_at      = NOW()
WHERE
    coins.symbol          IS DISTINCT FROM EXCLUDED.symbol     OR
    coins.name            IS DISTINCT FROM EXCLUDED.name       OR
    coins.market_cap_rank IS DISTINCT FROM EXCLUDED.market_cap_rank;
"""

# Pure INSERT for crypto_market — every run produces a new snapshot row
INSERT_MARKET_SQL = """
INSERT INTO crypto_market (
    coin_id,
    current_price,
    market_cap,
    total_volume,
    price_change_24h,
    volatility_score,
    extracted_at
)
VALUES (%s, %s, %s, %s, %s, %s, %s);
"""


# ---------------------------------------------------------------------------
# Helpers: dict → tuple converters
# ---------------------------------------------------------------------------

def _coins_to_tuples(coins_data: list[dict]) -> list[tuple]:
    """Convert coins dicts to parameter tuples for executemany."""
    return [
        (
            row["coin_id"],
            row["symbol"],
            row["name"],
            row["market_cap_rank"],
        )
        for row in coins_data
    ]


def _market_to_tuples(market_data: list[dict]) -> list[tuple]:
    """Convert market dicts to parameter tuples for executemany."""
    return [
        (
            row["coin_id"],
            row["current_price"],
            row["market_cap"],
            row["total_volume"],
            row["price_change_24h"],
            row["volatility_score"],
            row["extracted_at"],
        )
        for row in market_data
    ]


# ---------------------------------------------------------------------------
# Core Load Function
# ---------------------------------------------------------------------------

def load(coins_data: list[dict], market_data: list[dict]) -> dict:
    """
    Load transformed data into PostgreSQL — both tables in one transaction.

    Args:
        coins_data  : list[dict] from transform() — for coins reference table
        market_data : list[dict] from transform() — for crypto_market fact table

    Returns:
        dict with keys: coins_upserted, market_inserted, duration_seconds

    Raises:
        RuntimeError on any DB error (after rollback)
    """
    if not coins_data:
        raise ValueError("load() received empty coins_data.")
    if not market_data:
        raise ValueError("load() received empty market_data.")

    conn   = None
    result = {"coins_upserted": 0, "market_inserted": 0, "duration_seconds": 0.0}

    start = time.time()

    try:
        conn = get_connection()

        # Disable autocommit — we manage the transaction manually
        conn.autocommit = False

        with conn.cursor() as cur:

            # --- Step 1: UPSERT coins (metadata reference table) ---
            coins_tuples = _coins_to_tuples(coins_data)
            cur.executemany(UPSERT_COINS_SQL, coins_tuples)
            result["coins_upserted"] = len(coins_tuples)
            logger.info(
                f"UPSERT coins: {result['coins_upserted']} rows "
                f"(inserted or updated on conflict)."
            )

            # --- Step 2: INSERT market snapshots (time-series fact table) ---
            market_tuples = _market_to_tuples(market_data)
            cur.executemany(INSERT_MARKET_SQL, market_tuples)
            result["market_inserted"] = len(market_tuples)
            logger.info(
                f"INSERT crypto_market: {result['market_inserted']} new snapshots."
            )

        # --- Step 3: Commit both inserts atomically ---
        conn.commit()
        result["duration_seconds"] = round(time.time() - start, 3)

        logger.success(
            f"Load complete in {result['duration_seconds']}s — "
            f"{result['coins_upserted']} coins upserted, "
            f"{result['market_inserted']} market rows inserted."
        )

    except Exception as e:
        # Roll back BOTH inserts if anything fails
        if conn:
            conn.rollback()
            logger.warning("Transaction rolled back due to error.")
        logger.error(f"Load failed: {e}")
        raise RuntimeError(f"Load failed: {e}") from e

    finally:
        if conn:
            conn.autocommit = True   # restore default
            release_connection(conn)

    return result


# ---------------------------------------------------------------------------
# Run directly to verify (full extract → transform → load pipeline)
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    from extract import fetch_crypto_data
    from transform import transform

    raw              = fetch_crypto_data()
    coins, market    = transform(raw)
    result           = load(coins, market)

    print(f"\nLoad result: {result}")
