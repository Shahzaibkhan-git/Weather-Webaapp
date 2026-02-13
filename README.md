# Project Page URL
https://roadmap.sh/projects/weather-api-wrapper-service

# Weather API (FastAPI + Redis + Visual Crossing)
Simple weather API that fetches live weather data from Visual Crossing, caches responses in Redis, and applies request rate limiting.

## Features
- Fetch current weather by city from a third-party API.
- Cache weather responses in Redis with TTL.
- Return cached data on repeated requests.
- Rate limit endpoint usage per client IP.
- Run locally or with Docker Compose.

## Tech Stack
- Python 3.12
- FastAPI
- httpx
- redis-py
- slowapi
- Docker + Docker Compose

## Project Structure
```text
.
├── app/
│   └── main.py
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── .env
└── README.md
```

## Environment Variables
Create or update `.env`:

```env
WEATHER_API_KEY=your_visual_crossing_api_key
CACHE_TTL_SECONDS=43200
RATE_LIMIT=60/minute
UNIT_GROUP=metric
# For local run only:
# REDIS_URL=redis://127.0.0.1:6380/0
```

Notes:
- `WEATHER_API_KEY` is required.
- In Docker Compose, `REDIS_URL` is overridden to `redis://redis:6379/0`.
- In local mode, uncomment `REDIS_URL` and point to your Redis host/port.

## Run Locally (without Docker for API)
1. Create and activate virtual environment:
```bash
python3 -m venv .venv
source .venv/bin/activate
```

2. Install dependencies:
```bash
pip install --upgrade pip
pip install -r requirements.txt
```

3. Start Redis (any one option):
```bash
redis-server
```
or use Docker Redis:
```bash
docker run -d --name weather-redis -p 6380:6379 redis:latest
```

4. Ensure `.env` has:
```env
REDIS_URL=redis://127.0.0.1:6380/0
```
or if system Redis on default port:
```env
REDIS_URL=redis://127.0.0.1:6379/0
```

5. Run API:
```bash
uvicorn app.main:app --reload
```

6. Open docs:
- `http://127.0.0.1:8000/docs`

## Run with Docker Compose
1. Start services:
```bash
docker compose up
```

2. Rebuild only when needed (for example after changing `Dockerfile` or `requirements.txt`):
```bash
docker compose up --build
```

3. Run in background (optional):
```bash
docker compose up -d
```

4. Check services:
```bash
docker compose ps
docker compose logs -f api
```

5. Stop services:
```bash
docker compose down
```

6. Stop and remove volumes:
```bash
docker compose down -v
```

## API Endpoints
- `GET /health`
- `GET /weather?city=<city_name>`

### Example Requests
```bash
curl http://127.0.0.1:8000/health
curl "http://127.0.0.1:8000/weather?city=London"
curl "http://127.0.0.1:8000/weather?city=London"
```

Expected behavior:
- First weather request returns `"source": "api"`.
- Repeated request returns `"source": "cache"` until TTL expires.

## Response Shape
```json
{
  "source": "api",
  "data": {
    "city": "London",
    "resolved_address": "London, England, United Kingdom",
    "timezone": "Europe/London",
    "current_conditions": {}
  }
}
```

## Error Handling
- `400` validation issues, for example missing/invalid `city`.
- `404` city not found.
- `429` rate limit exceeded.
- `502` weather provider unavailable/error.
- `504` weather provider timeout.

## Caching Details
- Redis key format: `weather:<city_lowercase>`
- TTL from `CACHE_TTL_SECONDS` (default: `43200`, 12 hours)
- Value stored as JSON string

## Troubleshooting
- Error: `Bind for 0.0.0.0:6380 failed: port is already allocated`
Use one of these:
```bash
docker stop weather-redis && docker rm weather-redis
```
or change host port mapping in `docker-compose.yml`, for example:
```yaml
ports:
  - "6381:6379"
```

- Redis check:
```bash
redis-cli -p 6380 ping
```
Expected: `PONG`

- Compose service network:
Inside Docker, API must use `redis://redis:6379/0`, not `localhost`.

## Security Notes
- Do not commit `.env`.
- Rotate API keys if they were exposed.
