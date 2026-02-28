"""
extract.py — Task 2: Extract Layer
=====================================
Responsibilities:
  - Call CoinGecko public API (no key required)
  - Fetch top 20 coins by market cap in USD
  - Validate HTTP response + JSON structure
  - Retry with exponential backoff on failure (rate limit / server errors)
  - Save raw JSON to logs/raw/ for audit trail & debugging
  - Return clean list[dict] for the transform layer

Error Handling Strategy:
  - HTTP 429 (rate limit)  → wait + retry
  - HTTP 5xx (server)      → retry with backoff
  - HTTP 4xx (client)      → raise immediately (no retry)
  - JSON decode error      → raise with context
  - Network timeout        → retry
  - Empty response         → raise with context
"""

import os
import json
import time
import requests
from datetime import datetime, timezone
from pathlib import Path
from loguru import logger


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
BASE_URL   = "https://api.coingecko.com/api/v3/coins/markets"
PARAMS     = {
    "vs_currency": "usd",
    "order":       "market_cap_desc",
    "per_page":    20,
    "page":        1,
    "sparkline":   "false",
}
TIMEOUT        = 15          # seconds per request
MAX_RETRIES    = 3           # total attempts
BACKOFF_BASE   = 2           # seconds — doubles each retry
RAW_LOG_DIR    = Path("logs/raw")   # local audit log directory

# Required fields we expect in each coin record
REQUIRED_FIELDS = [
    "id", "symbol", "name", "current_price",
    "market_cap", "total_volume", "price_change_percentage_24h",
    "market_cap_rank"
]


# ---------------------------------------------------------------------------
# Raw JSON Logger
# ---------------------------------------------------------------------------

def _save_raw_json(data: list[dict]) -> None:
    """Save raw API response to logs/raw/<timestamp>.json for audit trail."""
    try:
        RAW_LOG_DIR.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        filepath  = RAW_LOG_DIR / f"raw_{timestamp}.json"
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
        logger.debug(f"Raw JSON saved → {filepath}")
    except Exception as e:
        # Non-fatal: logging failure should never kill the pipeline
        logger.warning(f"Could not save raw JSON log: {e}")


# ---------------------------------------------------------------------------
# Response Validator
# ---------------------------------------------------------------------------

def _validate_response(data: list) -> list[dict]:
    """
    Validate the API response:
      - Must be a non-empty list
      - Each record must contain all REQUIRED_FIELDS
    Returns validated list (drops any malformed records with a warning).
    """
    if not isinstance(data, list):
        raise ValueError(f"Expected list from API, got {type(data).__name__}")

    if len(data) == 0:
        raise ValueError("API returned an empty list — no coins fetched.")

    valid   = []
    dropped = 0

    for record in data:
        missing = [f for f in REQUIRED_FIELDS if f not in record]
        if missing:
            logger.warning(
                f"Dropping coin '{record.get('id', 'UNKNOWN')}' "
                f"— missing fields: {missing}"
            )
            dropped += 1
            continue
        valid.append(record)

    if dropped:
        logger.warning(f"{dropped} record(s) dropped due to missing fields.")

    if not valid:
        raise ValueError("All records were invalid — nothing to process.")

    logger.info(f"Validated {len(valid)} coin records from API.")
    return valid


# ---------------------------------------------------------------------------
# Core Fetch (with retry + exponential backoff)
# ---------------------------------------------------------------------------

def fetch_crypto_data() -> list[dict]:
    """
    Fetch top 20 coins from CoinGecko API.

    Retry logic:
      - Attempt 1 → immediate
      - Attempt 2 → wait 2s
      - Attempt 3 → wait 4s
      - HTTP 429  → respect Retry-After header if present

    Returns:
        list[dict] — validated raw coin records ready for transform layer.

    Raises:
        RuntimeError if all retries exhausted or a non-retryable error occurs.
    """
    last_exception = None

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            logger.info(
                f"Fetching CoinGecko API — attempt {attempt}/{MAX_RETRIES}"
            )

            response = requests.get(
                BASE_URL,
                params=PARAMS,
                timeout=TIMEOUT,
                headers={"Accept": "application/json"}
            )

            # --- Rate limit (429) ---
            if response.status_code == 429:
                retry_after = int(response.headers.get("Retry-After", BACKOFF_BASE * attempt))
                logger.warning(
                    f"Rate limited (HTTP 429). "
                    f"Waiting {retry_after}s before retry..."
                )
                time.sleep(retry_after)
                continue

            # --- Client errors (4xx) — no retry ---
            if 400 <= response.status_code < 500:
                raise RuntimeError(
                    f"Client error {response.status_code}: {response.text[:200]}"
                )

            # --- Server errors (5xx) — retry ---
            if response.status_code >= 500:
                logger.warning(
                    f"Server error {response.status_code}. "
                    f"Retrying in {BACKOFF_BASE ** attempt}s..."
                )
                time.sleep(BACKOFF_BASE ** attempt)
                continue

            # --- Success (2xx) ---
            response.raise_for_status()

            # Parse JSON
            try:
                data = response.json()
            except json.JSONDecodeError as e:
                raise ValueError(f"JSON decode failed: {e} | Body: {response.text[:200]}")

            # Validate structure
            validated = _validate_response(data)

            # Save raw audit log (non-blocking)
            _save_raw_json(data)

            logger.success(
                f"Successfully fetched {len(validated)} coins "
                f"from CoinGecko on attempt {attempt}."
            )
            return validated

        except (requests.ConnectionError, requests.Timeout) as e:
            last_exception = e
            wait = BACKOFF_BASE ** attempt
            logger.warning(
                f"Network error on attempt {attempt}: {e}. "
                f"Retrying in {wait}s..."
            )
            time.sleep(wait)
            continue

        except RuntimeError:
            raise   # Non-retryable — propagate immediately

        except Exception as e:
            last_exception = e
            logger.error(f"Unexpected error on attempt {attempt}: {e}")
            if attempt < MAX_RETRIES:
                time.sleep(BACKOFF_BASE ** attempt)
            continue

    raise RuntimeError(
        f"All {MAX_RETRIES} fetch attempts failed. "
        f"Last error: {last_exception}"
    )


# ---------------------------------------------------------------------------
# Run directly to verify
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    coins = fetch_crypto_data()
    print(f"\nFetched {len(coins)} coins. Top 3 preview:")
    for coin in coins[:3]:
        print(
            f"  {coin['market_cap_rank']:>2}. {coin['name']:<15} "
            f"${coin['current_price']:>12,.2f}  "
            f"24h: {coin.get('price_change_percentage_24h', 0):+.2f}%"
        )
