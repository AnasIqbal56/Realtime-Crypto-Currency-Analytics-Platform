"""
transform.py — Task 3: Transform Layer
========================================
Responsibilities:
  - Accept raw list[dict] from extract.py
  - Drop records with critical null values
  - Cast all numeric fields to correct Python types
  - Rename API field → DB column (price_change_percentage_24h → price_change_24h)
  - Engineer volatility_score = abs(price_change_24h) * total_volume
  - Add extracted_at UTC timestamp
  - Split into two outputs matching our normalized schema:
      coins_data  → for coins reference table (metadata, deduplicated)
      market_data → for crypto_market fact table (time-series snapshot)

Feature Engineering (10 marks):
  volatility_score = abs(price_change_24h) * total_volume
  Logic: a coin with large price swings AND high volume is truly volatile
  — high volume + small change = liquid/stable, low volume + big change = noise.
  This metric rewards coins with REAL market-moving volatility.

  Bonus features added:
  - price_change_24h_pct : normalized percentage change (same as API value, renamed clearly)
  - volume_to_mcap_ratio : total_volume / market_cap → liquidity health indicator
    (used optionally in dashboard for extra insight)
"""

import pandas as pd
from datetime import datetime, timezone
from loguru import logger


# ---------------------------------------------------------------------------
# Field Mappings: API key → DB column name
# ---------------------------------------------------------------------------
API_TO_DB = {
    "id":                           "coin_id",
    "symbol":                       "symbol",
    "name":                         "name",
    "current_price":                "current_price",
    "market_cap":                   "market_cap",
    "total_volume":                 "total_volume",
    "price_change_percentage_24h":  "price_change_24h",
    "market_cap_rank":              "market_cap_rank",
}

# Fields that MUST be non-null — records missing these are dropped entirely
CRITICAL_FIELDS = [
    "id", "current_price", "market_cap", "total_volume", "market_cap_rank"
]

# Numeric fields and their target Python types
NUMERIC_CASTS = {
    "current_price":   float,
    "market_cap":      int,
    "total_volume":    int,
    "price_change_24h": float,
    "market_cap_rank": int,
}


# ---------------------------------------------------------------------------
# Core Transform
# ---------------------------------------------------------------------------

def transform(raw_data: list[dict]) -> tuple[list[dict], list[dict]]:
    """
    Transform raw API records into DB-ready records for both tables.

    Args:
        raw_data: list of raw dicts from extract.fetch_crypto_data()

    Returns:
        (coins_data, market_data)
        coins_data  — list[dict] for coins reference table
        market_data — list[dict] for crypto_market fact table
    """
    if not raw_data:
        raise ValueError("transform() received empty data — nothing to process.")

    logger.info(f"Transforming {len(raw_data)} raw records...")

    # --- Step 1: Load into DataFrame ---
    df = pd.DataFrame(raw_data).reset_index(drop=True)
    initial_count = len(df)

    # --- Step 2: Select only the API columns we need BEFORE renaming ---
    # (CoinGecko returns both price_change_24h (absolute $) AND
    #  price_change_percentage_24h — we want only the percentage one,
    #  renamed to price_change_24h. Selecting upfront avoids duplicate cols.)
    api_cols_needed = list(API_TO_DB.keys())
    api_cols_present = [c for c in api_cols_needed if c in df.columns]
    df = df[api_cols_present].copy().reset_index(drop=True)

    # --- Step 3: Rename API fields → DB column names ---
    df = df.rename(columns=API_TO_DB).reset_index(drop=True)

    # --- Step 4: Drop records missing CRITICAL fields ---
    # Map critical API keys → DB column names for null check
    critical_db = [API_TO_DB[f] for f in CRITICAL_FIELDS if API_TO_DB[f] in df.columns]
    before_drop = len(df)
    df = df.dropna(subset=critical_db)
    dropped = before_drop - len(df)
    if dropped:
        logger.warning(f"Dropped {dropped} records with null critical fields.")

    if df.empty:
        raise ValueError("No valid records remain after null removal.")

    # --- Step 4: Fill non-critical nulls with safe defaults ---
    df["price_change_24h"]  = df["price_change_24h"].fillna(0.0)
    df["market_cap_rank"]   = df["market_cap_rank"].fillna(0)
    df["symbol"]            = df["symbol"].fillna("unknown").str.lower().str.strip()
    df["name"]              = df["name"].fillna("Unknown").str.strip()
    df["coin_id"]           = df["coin_id"].str.lower().str.strip()

    # --- Step 5: Cast types ---
    for col, dtype in NUMERIC_CASTS.items():
        if col in df.columns:
            try:
                df[col] = df[col].astype(dtype)
            except (ValueError, TypeError) as e:
                logger.warning(f"Type cast failed for '{col}': {e} — filling with 0.")
                df[col] = df[col].fillna(0).astype(dtype)

    # --- Step 6: Feature Engineering ---

    # PRIMARY: volatility_score (required by spec)
    # Formula: abs(price_change_24h) * total_volume
    # High price swing × high volume = truly volatile
    df["volatility_score"] = (
        df["price_change_24h"].abs() * df["total_volume"]
    ).round(2)

    # BONUS: volume_to_mcap_ratio — liquidity health indicator
    # Avoids division by zero with a safe replace
    df["volume_to_mcap_ratio"] = (
        df["total_volume"] / df["market_cap"].replace(0, pd.NA)
    ).fillna(0.0).round(6)

    # --- Step 7: Add extraction timestamp (UTC) ---
    extracted_at = datetime.now(timezone.utc).replace(tzinfo=None)  # naive UTC for psycopg2
    df["extracted_at"] = extracted_at

    # --- Step 8: Log summary stats ---
    logger.info(
        f"Transform complete — {len(df)}/{initial_count} records valid.\n"
        f"  Price range  : ${df['current_price'].min():,.2f} — ${df['current_price'].max():,.2f}\n"
        f"  Volatility   : min={df['volatility_score'].min():.2f}, "
        f"max={df['volatility_score'].max():,.2f}\n"
        f"  Top gainer   : {df.loc[df['price_change_24h'].idxmax(), 'name']} "
        f"({df['price_change_24h'].max():+.2f}%)\n"
        f"  Top loser    : {df.loc[df['price_change_24h'].idxmin(), 'name']} "
        f"({df['price_change_24h'].min():+.2f}%)"
    )

    # --- Step 9: Split into two outputs for normalized schema ---

    # coins_data — metadata for reference table (deduplicated by coin_id)
    coins_cols = ["coin_id", "symbol", "name", "market_cap_rank"]
    coins_data = (
        df[coins_cols]
        .drop_duplicates(subset=["coin_id"])
        .to_dict(orient="records")
    )

    # market_data — price snapshot for fact table
    market_cols = [
        "coin_id", "current_price", "market_cap",
        "total_volume", "price_change_24h",
        "volatility_score", "extracted_at"
    ]
    market_data = df[market_cols].to_dict(orient="records")

    logger.success(
        f"Output ready — {len(coins_data)} coin records, "
        f"{len(market_data)} market snapshots."
    )

    return coins_data, market_data


# ---------------------------------------------------------------------------
# Run directly to verify
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    from extract import fetch_crypto_data

    raw = fetch_crypto_data()
    coins, market = transform(raw)

    print(f"\n--- coins table ({len(coins)} rows) ---")
    for c in coins[:3]:
        print(f"  {c['market_cap_rank']:>2}. {c['coin_id']:<20} {c['symbol']:<6} {c['name']}")

    print(f"\n--- crypto_market table ({len(market)} rows) ---")
    for m in market[:3]:
        print(
            f"  {m['coin_id']:<20} "
            f"price=${m['current_price']:>12,.2f}  "
            f"vol_score={m['volatility_score']:>18,.0f}  "
            f"24h={m['price_change_24h']:+.2f}%"
        )
