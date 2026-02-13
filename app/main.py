import json
import os

import httpx
import redis
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Query, Request
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

load_dotenv()

WEATHER_API_KEY = os.getenv("WEATHER_API_KEY")
REDIS_URL = os.getenv("REDIS_URL", "redis://127.0.0.1:6380/0")
CACHE_TTL_SECONDS = int(os.getenv("CACHE_TTL_SECONDS", "43200"))
RATE_LIMIT = os.getenv("RATE_LIMIT", "60/minute")
UNIT_GROUP = os.getenv("UNIT_GROUP", "metric")

if not WEATHER_API_KEY:
    raise RuntimeError("WEATHER_API_KEY is missing in .env")

redis_client = redis.Redis.from_url(REDIS_URL, decode_responses=True)

app = FastAPI(title="Weather API")
limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/weather")
@limiter.limit(RATE_LIMIT)
async def get_weather(request: Request, city: str = Query(..., min_length=2)):
    city = city.strip()
    cache_key = f"weather:{city.lower()}"

    cached = redis_client.get(cache_key)
    if cached:
        return {"source": "cache", "data": json.loads(cached)}

    url = f"https://weather.visualcrossing.com/VisualCrossingWebServices/rest/services/timeline/{city}"
    params = {
        "unitGroup": UNIT_GROUP,
        "include": "current",
        "key": WEATHER_API_KEY,
        "contentType": "json",
    }

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(url, params=params)
    except httpx.TimeoutException:
        raise HTTPException(status_code=504, detail="Weather provider timeout")
    except httpx.RequestError:
        raise HTTPException(status_code=502, detail="Weather provider unavailable")

    if resp.status_code == 404:
        raise HTTPException(status_code=404, detail="City not found")
    if resp.status_code >= 400:
        raise HTTPException(status_code=502, detail="Weather provider error")

    raw = resp.json()
    payload = {
        "city": city,
        "resolved_address": raw.get("resolvedAddress"),
        "timezone": raw.get("timezone"),
        "current_conditions": raw.get("currentConditions", {}),
    }

    redis_client.setex(cache_key, CACHE_TTL_SECONDS, json.dumps(payload))
    return {"source": "api", "data": payload}
