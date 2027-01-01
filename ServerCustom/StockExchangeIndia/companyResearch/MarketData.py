import os
import httpx
import asyncio
import json
from urllib.parse import quote
from dotenv import load_dotenv

load_dotenv()

BASE_URL = os.getenv("EQUIBLES_BASE_URL", "https://api.equibles.com/v1")
API_KEY = os.getenv("EQUIBLES_API_KEY")

# Function 1: Fetches the latest market data for an exchange-qualified ticker.
async def api_get(ticker_symbol: str):
    if not API_KEY:
        raise ValueError("EQUIBLES_API_KEY is missing from the environment.")
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Accept": "application/json"
    }
    encoded_ticker = quote(ticker_symbol.strip().upper(), safe=":")
    async with httpx.AsyncClient(timeout=60.0) as client:
        response = await client.get(
            f"{BASE_URL.rstrip('/')}/prices/latest",
            headers=headers,
            params={"tickers": encoded_ticker}
        )
        response.raise_for_status()
        return response.json()

# Function 2: Fetches historical stock prices in daily, weekly and monthly intervals.
async def get_historical_prices(ticker_symbol: str):
    if not API_KEY:
        raise ValueError("EQUIBLES_API_KEY is missing from the environment.")
    if not ticker_symbol or not ticker_symbol.strip():
        raise ValueError("A ticker symbol is required.")
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Accept": "application/json"
    }
    encoded_ticker = quote(ticker_symbol.strip().upper(), safe=":")
    intervals = ["daily", "weekly", "monthly"]
    historical_data = {}
    async with httpx.AsyncClient(timeout=60.0) as client:
        for interval in intervals:
            response = await client.get(
                f"{BASE_URL.rstrip('/')}/stocks/{encoded_ticker}/prices",
                headers=headers,
                params={
                    "interval": interval,
                    "limit": 20
                }
            )
            response.raise_for_status()
            historical_data[interval] = response.json()
    return {
        "success": True,
        "ticker": ticker_symbol.upper(),
        "historical_prices": historical_data
    }

# Function 3: Tests historical prices for all three intervals.
async def TesterFunction():
    ticker_symbol = "XNSE:TCS"
    result = await get_historical_prices(ticker_symbol)
    print(f"\nHistorical Prices Test: {ticker_symbol}")
    print(json.dumps(result, indent=4, ensure_ascii=False))
    return result

async def main():
    await TesterFunction()

if __name__ == "__main__":
    asyncio.run(main())