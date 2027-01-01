import os
import httpx
from urllib.parse import quote
from dotenv import load_dotenv
import asyncio
import json

load_dotenv()

BASE_URL = os.getenv("EQUIBLES_BASE_URL", "https://api.equibles.com/v1")
API_KEY = os.getenv("EQUIBLES_API_KEY")

# Function 1: Makes an authenticated GET request to Equibles with optional query parameters.
async def api_get(endpoint: str, params: dict | None = None):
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
        return response.json()

# Function 2: Finds all Indian listings for a ticker and fetches their complete company profiles.
async def get_company_profile(ticker: str):
    if not ticker or not ticker.strip():
        raise ValueError("A company ticker is required.")
    ticker = ticker.strip().upper()
    # Step 1: Search for the ticker across available listings.
    listings_response = await api_get(
        "/listings",
        params={"query": ticker, "limit": 50}
    )
    listings = listings_response.get("data", [])
    # Step 2: Identify exact Indian ordinary-share listings.
    indian_matches = [
        listing for listing in listings
        if listing.get("ticker", "").split(":")[-1].upper() == ticker
        and listing.get("market") == "IN"
        and listing.get("securityType") == "OrdinaryShare"
        and listing.get("exchangeTradedProduct") is False
    ]
    if not indian_matches:
        raise ValueError(f"No Indian company listing found for ticker: {ticker}")
    # Step 3: Fetch the complete profile independently for every matching exchange.
    company_profiles = []
    for listing in indian_matches:
        selected_ticker = listing["ticker"]
        encoded_ticker = quote(selected_ticker, safe=":")
        profile = await api_get(f"/stocks/{encoded_ticker}")
        company_profiles.append(profile)
    # Step 4: Return all complete profiles in a flat array.
    return {
        "success": True,
        "count": len(company_profiles),
        "data": company_profiles
    }

# Function 3: Filters company profiles to retain only the 12 required Company Profile fields.
def filter_company_profile(result: dict):
    country_mapping = {
        "IN": "India",
        "US": "United States",
        "GB": "United Kingdom"
    }
    exchange_mapping = {
        "XNSE": "NSE",
        "XBOM": "BSE",
        "XNAS": "NASDAQ",
        "XNYS": "NYSE"
    }
    filtered_profiles = []
    for profile in result.get("data", []):
        filtered_profile = {
            "company_name": profile.get("companyName"),
            "ticker_symbol": profile.get("ticker"),
            "exchange": exchange_mapping.get(
                profile.get("exchange"),
                profile.get("exchange")
            ),
            "country": country_mapping.get(profile.get("market")),
            "market": profile.get("market"),
            "currency": profile.get("currency"),
            "company_description": profile.get("description"),
            "website": profile.get("website"),
            "sector": profile.get("sector"),
            "industry": profile.get("industry"),
            "market_capitalization": profile.get("marketCapitalization"),
            #"other_listings": profile.get("otherListings", [])
        }
        filtered_profiles.append(filtered_profile)
    return {
        "success": result.get("success", False),
        "count": len(filtered_profiles),
        "data": filtered_profiles
    }

async def main():
    raw_profile = await get_company_profile("RELIANCE")
    filtered_profile = filter_company_profile(raw_profile)
    print(json.dumps(filtered_profile, indent=4, ensure_ascii=False))

if __name__ == "__main__":
    asyncio.run(main())