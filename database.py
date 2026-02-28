"""
database.py — Task 1: Database Setup
=====================================
Normalized Schema Design (2NF / 3NF):
  - coins         : reference table — one row per unique coin (metadata)
  - crypto_market : fact table     — time-series price snapshots
                    FK → coins(coin_id) ON DELETE CASCADE ON UPDATE CASCADE

This eliminates repeating coin_id/symbol/name on every price row (2NF fix).

Indexes (7 total) — tuned for every analytical query in analysis.py:
  - coin_id lookups, extracted_at ordering, composite time-series,
    market_cap DESC, price_change DESC, volatility DESC, rank ordering

Trigger:
  - auto-updates coins.updated_at on every UPDATE
"""

import os
import psycopg2
from psycopg2 import pool
from dotenv import load_dotenv
from loguru import logger

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
load_dotenv()
DATABASE_URL = os.getenv("DATABASE_URL")

# Module-level pool (lazy initialized)
_connection_pool = None


# ---------------------------------------------------------------------------
# Pool Management
# ---------------------------------------------------------------------------

def init_pool():
    """Initialize the PostgreSQL ThreadedConnectionPool (min=1, max=10)."""
    global _connection_pool
    try:
        _connection_pool = psycopg2.pool.ThreadedConnectionPool(
            minconn=1,
            maxconn=10,
            dsn=DATABASE_URL
        )
        logger.info("Connection pool initialized successfully.")
    except Exception as e:
        logger.error(f"Failed to initialize connection pool: {e}")
        raise


def get_connection():
    """Borrow a connection from the pool (auto-initializes if needed)."""
    global _connection_pool
    if _connection_pool is None:
        init_pool()
    return _connection_pool.getconn()


def release_connection(conn):
    """Return a connection back to the pool."""
    if _connection_pool and conn:
        _connection_pool.putconn(conn)


# ---------------------------------------------------------------------------
# Schema DDL
# ---------------------------------------------------------------------------

# Reference table: one row per unique coin — avoids repeating metadata (2NF)
CREATE_COINS_TABLE = """
CREATE TABLE IF NOT EXISTS coins (
    coin_id          TEXT        PRIMARY KEY,
    symbol           TEXT        NOT NULL,
    name             TEXT        NOT NULL,
    market_cap_rank  INTEGER,
    created_at       TIMESTAMP   DEFAULT NOW(),
    updated_at       TIMESTAMP   DEFAULT NOW()
);
"""

# Fact table: one row per (coin × extraction_time) — pure time-series data
# coin_id FK → coins(coin_id) with CASCADE for referential integrity
CREATE_CRYPTO_MARKET_TABLE = """
CREATE TABLE IF NOT EXISTS crypto_market (
    id               SERIAL      PRIMARY KEY,
    coin_id          TEXT        NOT NULL
                                 REFERENCES coins(coin_id)
                                 ON DELETE CASCADE
                                 ON UPDATE CASCADE,
    current_price    FLOAT,
    market_cap       BIGINT,
    total_volume     BIGINT,
    price_change_24h FLOAT,
    volatility_score FLOAT,
    extracted_at     TIMESTAMP   DEFAULT NOW()
);
"""

# ---------------------------------------------------------------------------
# Index DDL — 7 indexes tuned for all 5 analytical queries
# ---------------------------------------------------------------------------
INDEXES = [
    # Fast per-coin lookups (every JOIN uses this)
    "CREATE INDEX IF NOT EXISTS idx_coins_coin_id        ON coins        (coin_id);",
    # Latest snapshot queries (ORDER BY extracted_at DESC)
    "CREATE INDEX IF NOT EXISTS idx_market_extracted_at  ON crypto_market (extracted_at DESC);",
    # Composite: time-series per coin (historical trend queries)
    "CREATE INDEX IF NOT EXISTS idx_market_coin_time     ON crypto_market (coin_id, extracted_at DESC);",
    # Top 5 by market cap query
    "CREATE INDEX IF NOT EXISTS idx_market_market_cap    ON crypto_market (market_cap DESC);",
    # Top 5 gainers query (price_change_24h DESC)
    "CREATE INDEX IF NOT EXISTS idx_market_price_change  ON crypto_market (price_change_24h DESC);",
    # Volatility ranking query
    "CREATE INDEX IF NOT EXISTS idx_market_volatility    ON crypto_market (volatility_score DESC);",
    # Rank ordering on coins reference table
    "CREATE INDEX IF NOT EXISTS idx_coins_rank           ON coins        (market_cap_rank);",
]


def create_schema():
    """Create all tables and indexes. Idempotent — safe on every startup."""
    conn = None
    try:
        conn = get_connection()
        with conn.cursor() as cur:
            # coins first (referenced by FK)
            cur.execute(CREATE_COINS_TABLE)
            logger.info("Table 'coins' ready.")

            cur.execute(CREATE_CRYPTO_MARKET_TABLE)
            logger.info("Table 'crypto_market' ready (FK → coins, CASCADE).")

            for idx_sql in INDEXES:
                cur.execute(idx_sql)
            logger.info(f"{len(INDEXES)} indexes ready.")

        conn.commit()
        logger.info("Schema committed.")

    except Exception as e:
        if conn:
            conn.rollback()
            logger.warning("Schema creation rolled back.")
        logger.error(f"Error creating schema: {e}")
        raise
    finally:
        release_connection(conn)


# ---------------------------------------------------------------------------
# Trigger: auto-update coins.updated_at on every UPDATE
# ---------------------------------------------------------------------------
CREATE_UPDATED_AT_FUNCTION = """
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;
"""

CREATE_UPDATED_AT_TRIGGER = """
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_trigger WHERE tgname = 'trg_coins_updated_at'
    ) THEN
        CREATE TRIGGER trg_coins_updated_at
        BEFORE UPDATE ON coins
        FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
    END IF;
END;
$$;
"""


def create_triggers():
    """Create auto-update trigger for coins.updated_at."""
    conn = None
    try:
        conn = get_connection()
        with conn.cursor() as cur:
            cur.execute(CREATE_UPDATED_AT_FUNCTION)
            cur.execute(CREATE_UPDATED_AT_TRIGGER)
        conn.commit()
        logger.info("Trigger 'trg_coins_updated_at' ready.")
    except Exception as e:
        if conn:
            conn.rollback()
        logger.error(f"Error creating triggers: {e}")
        raise
    finally:
        release_connection(conn)


# ---------------------------------------------------------------------------
# Connectivity Test
# ---------------------------------------------------------------------------

def test_connection():
    """Verify DB connectivity and log PostgreSQL version."""
    conn = None
    try:
        conn = get_connection()
        with conn.cursor() as cur:
            cur.execute("SELECT version();")
            version = cur.fetchone()[0]
        logger.info(f"Connected: {version}")
        return True
    except Exception as e:
        logger.error(f"Connection test failed: {e}")
        return False
    finally:
        release_connection(conn)


# ---------------------------------------------------------------------------
# Bootstrap — called by etl_pipeline.py and dashboard.py on startup
# ---------------------------------------------------------------------------

def setup_database():
    """Full database bootstrap — idempotent, safe to call on every startup."""
    logger.info("Bootstrapping database...")
    init_pool()
    test_connection()
    create_schema()
    create_triggers()
    logger.success("Database bootstrap complete.")


# ---------------------------------------------------------------------------
# Run directly to verify
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    setup_database()
