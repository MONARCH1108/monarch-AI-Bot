import os
import httpx
import asyncio
import json
from datetime import datetime, timezone, timedelta, date
from urllib.parse import quote
from dotenv import load_dotenv

load_dotenv()

BASE_URL = os.getenv("EQUIBLES_BASE_URL", "https://api.equibles.com/v1")
API_KEY = os.getenv("EQUIBLES_API_KEY")

# Configuration
AVERAGE_VOLUME_SESSIONS = 20
ONE_YEAR_DATE_TOLERANCE_DAYS = 7

# 1. Fetch data from Equibles API
async def api_get(endpoint: str, params: dict = None):
    if not API_KEY:
        raise ValueError("EQUIBLES_API_KEY is missing from the environment.")
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Accept": "application/json"
    }
    async with httpx.AsyncClient(timeout=60.0) as client:
        response = await client.get(
            f"{BASE_URL.rstrip('/')}/{endpoint.lstrip('/')}",
            headers=headers,
            params=params
        )
        response.raise_for_status()
        result = response.json()
        if not isinstance(result, dict):
            raise ValueError(f"Unexpected API response format from {endpoint}.")
        return result

# 2. Fetch latest market data
async def get_latest_market_data(ticker_symbol: str):
    normalized_ticker = ticker_symbol.strip().upper()
    response = await api_get(
        "prices/latest",
        {"tickers": normalized_ticker}
    )
    data = response.get("data", [])
    if isinstance(data, dict):
        data = [data]
    if not isinstance(data, list):
        raise ValueError("Unexpected latest market data response format.")
    for item in data:
        if isinstance(item, dict) and item.get("ticker", "").upper() == normalized_ticker:
            return item
    not_found = response.get("notFound", [])
    raise ValueError(
        f"No latest market data found for {normalized_ticker}. "
        f"Provider response: {not_found}"
    )

# 3. Fetch historical prices for daily, weekly and monthly intervals
async def get_historical_prices(ticker_symbol: str):
    if not ticker_symbol or not ticker_symbol.strip():
        raise ValueError("A ticker symbol is required.")
    normalized_ticker = ticker_symbol.strip().upper()
    encoded_ticker = quote(normalized_ticker, safe=":")
    intervals = {
        "daily": 260,
        "weekly": 52,
        "monthly": 12
    }
    historical_data = {}
    for interval, limit in intervals.items():
        response = await api_get(
            f"stocks/{encoded_ticker}/prices",
            {
                "interval": interval,
                "limit": limit
            }
        )
        historical_data[interval] = response
    return historical_data

# 4. Safely parse a historical date
def parse_bar_date(value):
    if not value:
        return None
    try:
        return date.fromisoformat(str(value)[:10])
    except (ValueError, TypeError):
        return None

# 5. Sort historical bars from newest to oldest
def sort_daily_bars(daily_bars: list):
    valid_bars = [
        bar for bar in daily_bars
        if isinstance(bar, dict)
    ]
    return sorted(
        valid_bars,
        key=lambda item: item.get("date", ""),
        reverse=True
    )

# 6. Calculate daily price movement independently
def calculate_daily_change(current_price, previous_close):
    if current_price is None or previous_close is None or previous_close == 0:
        return {
            "change": None,
            "change_percent": None
        }
    change = current_price - previous_close
    change_percent = (change / previous_close) * 100
    return {
        "change": round(change, 4),
        "change_percent": round(change_percent, 4)
    }

# 7. Calculate average trading volume from the latest 20 sessions
def calculate_average_volume(daily_bars: list):
    volumes = [
        bar.get("volume")
        for bar in daily_bars[:AVERAGE_VOLUME_SESSIONS]
        if isinstance(bar.get("volume"), (int, float))
    ]
    if not volumes:
        return None
    return round(sum(volumes) / len(volumes), 2)

# 8. Calculate 52-week high and low using intraday high/low
def calculate_52_week_range(daily_bars: list):
    if not daily_bars:
        return {
            "high": None,
            "low": None,
            "high_date": None,
            "low_date": None
        }
    dated_bars = []
    for bar in daily_bars:
        bar_date = parse_bar_date(bar.get("date"))
        if bar_date:
            dated_bars.append((bar_date, bar))
    if not dated_bars:
        return {
            "high": None,
            "low": None,
            "high_date": None,
            "low_date": None
        }
    latest_date = max(item[0] for item in dated_bars)
    cutoff_date = latest_date - timedelta(days=365)
    window_bars = [
        (bar_date, bar)
        for bar_date, bar in dated_bars
        if cutoff_date <= bar_date <= latest_date
    ]
    high_candidates = [
        (bar_date, bar.get("high"))
        for bar_date, bar in window_bars
        if isinstance(bar.get("high"), (int, float))
    ]
    low_candidates = [
        (bar_date, bar.get("low"))
        for bar_date, bar in window_bars
        if isinstance(bar.get("low"), (int, float))
    ]
    if not high_candidates or not low_candidates:
        return {
            "high": None,
            "low": None,
            "high_date": None,
            "low_date": None
        }
    high_date, high_value = max(high_candidates, key=lambda item: item[1])
    low_date, low_value = min(low_candidates, key=lambda item: item[1])
    return {
        "high": high_value,
        "low": low_value,
        "high_date": high_date.isoformat(),
        "low_date": low_date.isoformat()
    }

# 9. Calculate historical price performance using adjusted closing prices
def calculate_price_performance(daily_bars: list):
    if not daily_bars:
        return {}
    def get_adjusted_price(bar):
        adjusted = bar.get("adjustedClose")
        if adjusted is not None:
            return adjusted
        return bar.get("close")
    latest_bar = daily_bars[0]
    latest_price = get_adjusted_price(latest_bar)
    if latest_price is None:
        return {}
    performance = {}
    # These periods represent trading-session intervals from the latest observation.
    periods = {
        "1_month": 21,
        "3_months": 63,
        "6_months": 126
    }
    for period, intervals in periods.items():
        historical_index = intervals
        if len(daily_bars) > historical_index:
            historical_price = get_adjusted_price(daily_bars[historical_index])
            if historical_price is not None and historical_price != 0:
                performance[period] = round(
                    ((latest_price - historical_price) / historical_price) * 100,
                    4
                )
            else:
                performance[period] = None
        else:
            performance[period] = None
    # One-year performance uses the closest available trading session to the
    # calendar date one year before the latest observation.
    latest_date = parse_bar_date(latest_bar.get("date"))
    one_year_price = None
    if latest_date:
        target_date = latest_date - timedelta(days=365)
        dated_candidates = []
        for bar in daily_bars:
            bar_date = parse_bar_date(bar.get("date"))
            historical_price = get_adjusted_price(bar)
            if bar_date and historical_price is not None:
                difference = abs((bar_date - target_date).days)
                if difference <= ONE_YEAR_DATE_TOLERANCE_DAYS:
                    dated_candidates.append(
                        (difference, bar_date, historical_price)
                    )
        if dated_candidates:
            _, _, one_year_price = min(
                dated_candidates,
                key=lambda item: item[0]
            )
    if one_year_price is not None and one_year_price != 0:
        performance["1_year"] = round(
            ((latest_price - one_year_price) / one_year_price) * 100,
            4
        )
    else:
        performance["1_year"] = None
    return performance

# 10. Normalize historical price bars
def normalize_historical_prices(response: dict):
    if not isinstance(response, dict):
        return {
            "ticker": None,
            "currency": None,
            "data": [],
            "meta": None,
            "note": "Invalid or missing historical response."
        }
    return {
        "ticker": response.get("ticker"),
        "currency": response.get("currency"),
        "data": response.get("data", []),
        "meta": response.get("meta"),
        "note": response.get("note")
    }

# 11. Retrieve all market data fields for a company
async def get_market_data(ticker_symbol: str):
    if not ticker_symbol or not ticker_symbol.strip():
        raise ValueError("A ticker symbol is required.")
    normalized_ticker = ticker_symbol.strip().upper()
    latest_data = await get_latest_market_data(normalized_ticker)
    historical_response = await get_historical_prices(normalized_ticker)
    daily_response = historical_response.get("daily", {})
    weekly_response = historical_response.get("weekly", {})
    monthly_response = historical_response.get("monthly", {})
    daily_bars = sort_daily_bars(daily_response.get("data", []))
    # Use the historical latest bar as a fallback for latest price fields.
    latest_bar = daily_bars[0] if daily_bars else {}
    current_price = latest_data.get("close")
    if current_price is None:
        current_price = latest_bar.get("close")
    previous_close = latest_data.get("previousClose")
    if previous_close is None and len(daily_bars) > 1:
        previous_close = daily_bars[1].get("close")
    calculated_change = calculate_daily_change(
        current_price,
        previous_close
    )
    # Calculate daily movement from the price and previous close where possible.
    daily_change = calculated_change["change"]
    daily_change_percent = calculated_change["change_percent"]
    if daily_change is None:
        daily_change = latest_data.get("change")
    if daily_change_percent is None:
        daily_change_percent = latest_data.get("changePercent")
    # Calculate the 52-week range directly from daily intraday highs and lows.
    week_range = calculate_52_week_range(daily_bars)
    return {
        "ticker": normalized_ticker,
        "provider_ticker": latest_data.get("ticker"),
        "currency": latest_data.get("currency") or daily_response.get("currency"),
        "market_data": {
            "current_stock_price": current_price,
            "previous_closing_price": previous_close,
            "daily_price_change": daily_change,
            "daily_percentage_change": daily_change_percent,
            "opening_price": latest_data.get("open", latest_bar.get("open")),
            "day_high": latest_data.get("high", latest_bar.get("high")),
            "day_low": latest_data.get("low", latest_bar.get("low")),
            "52_week_high": week_range["high"],
            "52_week_low": week_range["low"],
            "52_week_high_date": week_range["high_date"],
            "52_week_low_date": week_range["low_date"],
            "trading_volume": latest_data.get("volume", latest_bar.get("volume")),
            "average_trading_volume": calculate_average_volume(daily_bars),
            "price_performance": calculate_price_performance(daily_bars),
            "beta": None
        },
        "historical_prices": {
            "daily": normalize_historical_prices(daily_response),
            "weekly": normalize_historical_prices(weekly_response),
            "monthly": normalize_historical_prices(monthly_response)
        },
        "calculation_metadata": {
            "average_volume_period": "Latest 20 available daily trading sessions",
            "52_week_range_basis": "Maximum daily high and minimum daily low over the latest 365 calendar days",
            "price_performance_basis": "Adjusted close where available; otherwise unadjusted close. Provider adjustment methodology not independently verified.",
            "price_performance_periods": {
                "1_month": "21 trading-session intervals (22 observations)",
                "3_months": "63 trading-session intervals (64 observations)",
                "6_months": "126 trading-session intervals (127 observations)",
                "1_year": "Closest available trading session to the calendar date one year before the latest observation, within 7 calendar days"
            },
            "beta_status": "unavailable_benchmark_data_required",
            "data_source": "Equibles",
            "retrieved_at": datetime.now(timezone.utc).isoformat()
        }
    }

# 12. Test all market data fields
async def TesterFunction():
    ticker_symbol = "XNSE:TCS"
    result = await get_market_data(ticker_symbol)
    print(f"\nMarket Data Test: {ticker_symbol}")
    print(json.dumps(result, indent=4, ensure_ascii=False))
    return result

# 13. Run test
async def main():
    await TesterFunction()

if __name__ == "__main__":
    asyncio.run(main())