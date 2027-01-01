import logging
import httpx
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from StockExchangeIndia.companyResearch.companyProfile import (
    get_company_profile,
    filter_company_profile
)

logging.basicConfig(level=logging.ERROR)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Monarch Finance API",
    description="Backend API for Monarch Company Research and Financial Data.",
    version="1.0.0"
)

class CompanyProfileRequest(BaseModel):
    ticker: str = Field(
        ...,
        min_length=1,
        description="Company ticker symbol. Example: RELIANCE"
    )

@app.get("/Finance/Health")
async def root():
    return {
        "success": True,
        "message": "Monarch Finance API is running."
    }

@app.post("/Finance/CompanyProfile")
async def company_profile(request: CompanyProfileRequest):
    ticker = request.ticker.strip().upper()
    if not ticker:
        raise HTTPException(
            status_code=422,
            detail="A valid company ticker is required."
        )
    try:
        raw_profile = await get_company_profile(ticker)
        filtered_profile = filter_company_profile(raw_profile)
        return filtered_profile
    except ValueError as error:
        raise HTTPException(
            status_code=404,
            detail=str(error)
        )
    except httpx.HTTPStatusError as error:
        logger.error(
            "Equibles API returned HTTP %s for ticker %s",
            error.response.status_code,
            ticker
        )
        raise HTTPException(
            status_code=502,
            detail="The financial data provider returned an error."
        )
    except httpx.RequestError:
        logger.exception(
            "Could not connect to Equibles while fetching %s",
            ticker
        )
        raise HTTPException(
            status_code=502,
            detail="Could not connect to the financial data provider."
        )
    except Exception:
        logger.exception(
            "Unexpected error while fetching company profile for %s",
            ticker
        )
        raise HTTPException(
            status_code=500,
            detail="An internal server error occurred."
        )