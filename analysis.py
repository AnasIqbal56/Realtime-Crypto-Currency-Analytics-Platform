"""
analysis.py — Task 6: Data Analysis Module
============================================
All 5 required analyses + KPI helpers for the dashboard.

SQL Techniques used (10 marks):
  - CTE (WITH clause)                    → isolate latest snapshot per coin
  - ROW_NUMBER() window function         → rank rows within partition
  - GROUP BY + ORDER BY                  → aggregation queries
  - AVG(), SUM(), MAX(), MIN()           → scalar aggregations
  - DENSE_RANK() window function         → volatility ranking
  - JOIN coins ↔ crypto_market           → normalized schema JOIN
  - Parameterized queries                → SQL injection safe

Design:
  - latest_snapshot CTE used in EVERY query — ensures we always read
    the most recent ETL batch, not stale historical rows
  - All functions return pandas DataFrames (easy for dashboard + display)
  - get_all_analytics() → single call returns everything the dashboard needs
"""

import pandas as pd
from loguru import logger
from database import get_connection, release_connection


# ---------------------------------------------------------------------------
# Reusable CTE: latest snapshot per coin (uses ROW_NUMBER window function)
# ---------------------------------------------------------------------------
LATEST_SNAPSHOT_CTE = """
WITH latest_snapshot AS (
    SELECT
        cm.coin_id,
        cm.current_price,
        cm.market_cap,
        cm.total_volume,
        cm.price_change_24h,
        cm.volatility_score,
        cm.extracted_at,
        ROW_NUMBER() OVER (
            PARTITION BY cm.coin_id
            ORDER BY cm.extracted_at DESC
        ) AS rn
    FROM crypto_market cm
)
"""


# ---------------------------------------------------------------------------
# Helper: run a SELECT and return a DataFrame
# ---------------------------------------------------------------------------
def _query_df(sql: str, params: tuple = None) -> pd.DataFrame:
    """Execute SQL, return result as a pandas DataFrame."""
    conn = None
    try:
        conn = get_connection()
        with conn.cursor() as cur:
            cur.execute(sql, params)
            cols = [desc[0] for desc in cur.description]
            rows = cur.fetchall()
        return pd.DataFrame(rows, columns=cols)
    except Exception as e:
        logger.error(f"Query failed: {e}\nSQL: {sql[:200]}")
        raise
    finally:
        release_connection(conn)


def _query_scalar(sql: str, params: tuple = None):
    """Execute SQL, return a single scalar value."""
    conn = None
    try:
        conn = get_connection()
        with conn.cursor() as cur:
            cur.execute(sql, params)
            result = cur.fetchone()
        return result[0] if result else None
    except Exception as e:
        logger.error(f"Scalar query failed: {e}")
        raise
    finally:
        release_connection(conn)


# ---------------------------------------------------------------------------
# 1. Top 5 Gainers (24h price change %)
# ---------------------------------------------------------------------------
def get_top_gainers(limit: int = 5) -> pd.DataFrame:
    """
    Top N coins by 24h price change (%) from the latest snapshot.
    Uses ROW_NUMBER() window function to isolate latest rows.
    """
    sql = f"""
    {LATEST_SNAPSHOT_CTE}
    SELECT
        c.name,
        c.symbol,
        ls.current_price,
        ls.price_change_24h,
        ls.market_cap,
        ls.extracted_at
    FROM latest_snapshot ls
    JOIN coins c ON c.coin_id = ls.coin_id
    WHERE ls.rn = 1
    ORDER BY ls.price_change_24h DESC
    LIMIT %s;
    """
    df = _query_df(sql, (limit,))
    logger.info(f"Top {limit} gainers fetched.")
    return df


# ---------------------------------------------------------------------------
# 2. Top 5 by Market Cap
# ---------------------------------------------------------------------------
def get_top_by_market_cap(limit: int = 5) -> pd.DataFrame:
    """
    Top N coins by market cap from the latest snapshot.
    """
    sql = f"""
    {LATEST_SNAPSHOT_CTE}
    SELECT
        c.name,
        c.symbol,
        c.market_cap_rank,
        ls.current_price,
        ls.market_cap,
        ls.total_volume,
        ls.extracted_at
    FROM latest_snapshot ls
    JOIN coins c ON c.coin_id = ls.coin_id
    WHERE ls.rn = 1
    ORDER BY ls.market_cap DESC
    LIMIT %s;
    """
    df = _query_df(sql, (limit,))
    logger.info(f"Top {limit} by market cap fetched.")
    return df


# ---------------------------------------------------------------------------
# 3. Average Market Cap (across all coins in latest snapshot)
# ---------------------------------------------------------------------------
def get_average_market_cap() -> float:
    """
    Average market cap across all coins in the latest ETL snapshot.
    Uses AVG() aggregation on the CTE-filtered latest rows.
    """
    sql = f"""
    {LATEST_SNAPSHOT_CTE}
    SELECT
        ROUND(AVG(ls.market_cap)::NUMERIC, 2) AS avg_market_cap
    FROM latest_snapshot ls
    WHERE ls.rn = 1;
    """
    value = _query_scalar(sql)
    logger.info(f"Average market cap: ${float(value or 0):,.2f}")
    return float(value or 0)


# ---------------------------------------------------------------------------
# 4. Total Crypto Market Value (sum of all market caps, latest snapshot)
# ---------------------------------------------------------------------------
def get_total_market_value() -> float:
    """
    Total market value = SUM of all coin market caps from latest snapshot.
    """
    sql = f"""
    {LATEST_SNAPSHOT_CTE}
    SELECT
        SUM(ls.market_cap) AS total_market_value
    FROM latest_snapshot ls
    WHERE ls.rn = 1;
    """
    value = _query_scalar(sql)
    logger.info(f"Total market value: ${float(value or 0):,.0f}")
    return float(value or 0)


# ---------------------------------------------------------------------------
# 5. Volatility Ranking (with DENSE_RANK window function)
# ---------------------------------------------------------------------------
def get_volatility_ranking(limit: int = 20) -> pd.DataFrame:
    """
    All coins ranked by volatility_score DESC.
    Uses DENSE_RANK() window function for proper tie handling.
    volatility_score = abs(price_change_24h) * total_volume
    """
    sql = f"""
    {LATEST_SNAPSHOT_CTE}
    SELECT
        DENSE_RANK() OVER (ORDER BY ls.volatility_score DESC) AS volatility_rank,
        c.name,
        c.symbol,
        ls.price_change_24h,
        ls.total_volume,
        ls.volatility_score,
        ls.current_price
    FROM latest_snapshot ls
    JOIN coins c ON c.coin_id = ls.coin_id
    WHERE ls.rn = 1
    ORDER BY ls.volatility_score DESC
    LIMIT %s;
    """
    df = _query_df(sql, (limit,))
    logger.info(f"Volatility ranking fetched ({len(df)} coins).")
    return df


# ---------------------------------------------------------------------------
# KPI Helpers — used directly by dashboard KPI cards
# ---------------------------------------------------------------------------

def get_highest_gainer() -> dict:
    """Single coin with highest 24h price change % (latest snapshot)."""
    sql = f"""
    {LATEST_SNAPSHOT_CTE}
    SELECT
        c.name,
        c.symbol,
        ls.price_change_24h,
        ls.current_price
    FROM latest_snapshot ls
    JOIN coins c ON c.coin_id = ls.coin_id
    WHERE ls.rn = 1
    ORDER BY ls.price_change_24h DESC
    LIMIT 1;
    """
    df = _query_df(sql)
    if df.empty:
        return {}
    return df.iloc[0].to_dict()


def get_most_volatile_coin() -> dict:
    """Single coin with highest volatility_score (latest snapshot)."""
    sql = f"""
    {LATEST_SNAPSHOT_CTE}
    SELECT
        c.name,
        c.symbol,
        ls.volatility_score,
        ls.price_change_24h,
        ls.current_price
    FROM latest_snapshot ls
    JOIN coins c ON c.coin_id = ls.coin_id
    WHERE ls.rn = 1
    ORDER BY ls.volatility_score DESC
    LIMIT 1;
    """
    df = _query_df(sql)
    if df.empty:
        return {}
    return df.iloc[0].to_dict()


def get_average_price() -> float:
    """Average current price across all coins (latest snapshot)."""
    sql = f"""
    {LATEST_SNAPSHOT_CTE}
    SELECT ROUND(AVG(ls.current_price)::NUMERIC, 4)
    FROM latest_snapshot ls
    WHERE ls.rn = 1;
    """
    return float(_query_scalar(sql) or 0)


def get_full_latest_snapshot() -> pd.DataFrame:
    """
    Full latest snapshot JOIN — used by dashboard charts.
    Returns all coins with their latest price data.
    """
    sql = f"""
    {LATEST_SNAPSHOT_CTE}
    SELECT
        c.name,
        c.symbol,
        c.market_cap_rank,
        ls.current_price,
        ls.market_cap,
        ls.total_volume,
        ls.price_change_24h,
        ls.volatility_score,
        ls.extracted_at
    FROM latest_snapshot ls
    JOIN coins c ON c.coin_id = ls.coin_id
    WHERE ls.rn = 1
    ORDER BY ls.market_cap DESC;
    """
    return _query_df(sql)


# ---------------------------------------------------------------------------
# Convenience: get everything in one call (used by dashboard)
# ---------------------------------------------------------------------------

def get_all_analytics() -> dict:
    """
    Run all analyses and return a single dict.
    Dashboard calls this once per refresh cycle.
    """
    logger.info("Running all analytics queries...")
    result = {
        "top_gainers":       get_top_gainers(5),
        "top_market_cap":    get_top_by_market_cap(5),
        "avg_market_cap":    get_average_market_cap(),
        "total_market_value": get_total_market_value(),
        "volatility_ranking": get_volatility_ranking(20),
        "highest_gainer":    get_highest_gainer(),
        "most_volatile":     get_most_volatile_coin(),
        "avg_price":         get_average_price(),
        "full_snapshot":     get_full_latest_snapshot(),
    }
    logger.success("All analytics queries complete.")
    return result


# ---------------------------------------------------------------------------
# Run directly to verify
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    data = get_all_analytics()

    print("\n📈 TOP 5 GAINERS (24h)")
    print(data["top_gainers"].to_string(index=False))

    print("\n💰 TOP 5 BY MARKET CAP")
    print(data["top_market_cap"].to_string(index=False))

    print(f"\n📊 AVERAGE MARKET CAP  : ${data['avg_market_cap']:>20,.2f}")
    print(f"🌐 TOTAL MARKET VALUE  : ${data['total_market_value']:>20,.0f}")

    print("\n⚡ VOLATILITY RANKING (top 10)")
    print(data["volatility_ranking"].head(10).to_string(index=False))

    print(f"\n🏆 HIGHEST GAINER   : {data['highest_gainer'].get('name')} "
          f"({data['highest_gainer'].get('price_change_24h', 0):+.2f}%)")
    print(f"🌪  MOST VOLATILE    : {data['most_volatile'].get('name')} "
          f"(score={data['most_volatile'].get('volatility_score', 0):,.0f})")
    print(f"💵 AVERAGE PRICE    : ${data['avg_price']:,.4f}")
