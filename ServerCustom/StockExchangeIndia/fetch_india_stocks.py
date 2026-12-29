import os
import asyncio
import httpx
from dotenv import load_dotenv
import json
import asyncio
import json

load_dotenv()

BASE_URL = os.getenv("EQUIBLES_BASE_URL")
API_KEY = os.getenv("EQUIBLES_API_KEY")

async def fetch_india_markets():
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Accept": "application/json"
    }
    async with httpx.AsyncClient(timeout=60.0) as client:
        response = await client.get(
            f"{BASE_URL.rstrip('/')}/markets",
            headers=headers
        )
        response.raise_for_status()
        data = response.json()
        india_markets = [
            market
            for market in data.get("data", [])
            if market.get("country") == "IN"
        ]
        return {
            "success": True,
            "country": "India",
            "country_code": "IN",
            "total_markets": len(india_markets),
            "markets": india_markets
        }


async def main():
    markets = await fetch_india_markets()
    print(json.dumps(markets, indent=4, ensure_ascii=False))

if __name__ == "__main__":
    asyncio.run(main())