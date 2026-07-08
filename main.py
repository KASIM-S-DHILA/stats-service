import time
import uuid

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response

# ---- Config ---------------------------------------------------------------

ALLOWED_ORIGIN = "https://dash-i28uvo.example.com"
EMAIL = "24f3000643@ds.study.iitm.ac.in"  # <-- set this before deploying

app = FastAPI()

# ---- Strict single-origin CORS --------------------------------------------
# CORSMiddleware handles preflight (OPTIONS) automatically:
#   - if Origin matches allow_origins -> adds ACAO header (and answers preflight)
#   - if Origin does NOT match         -> no ACAO header is added at all
# No wildcards are used, so only the exact origin below ever gets the header.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[ALLOWED_ORIGIN],
    allow_credentials=False,
    allow_methods=["GET", "OPTIONS"],
    allow_headers=["*"],
)


# ---- Request ID + process time middleware ----------------------------------
class TimingAndRequestIdMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        request_id = str(uuid.uuid4())
        start = time.perf_counter()
        response: Response = await call_next(request)
        duration = time.perf_counter() - start
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Process-Time"] = f"{duration:.6f}"
        return response


app.add_middleware(TimingAndRequestIdMiddleware)


# ---- Endpoint ---------------------------------------------------------------
@app.get("/stats")
async def stats(values: str):
    if values is None or values.strip() == "":
        raise HTTPException(
            status_code=400, detail="values query parameter is required"
        )

    try:
        parsed = [int(v.strip()) for v in values.split(",") if v.strip() != ""]
    except ValueError:
        raise HTTPException(
            status_code=400, detail="values must be a comma-separated list of integers"
        )

    if not parsed:
        raise HTTPException(
            status_code=400, detail="values must contain at least one integer"
        )

    count = len(parsed)
    total = sum(parsed)
    mean = total / count

    return {
        "email": EMAIL,
        "count": count,
        "sum": total,
        "min": min(parsed),
        "max": max(parsed),
        "mean": mean,
    }


@app.get("/")
async def root():
    return {"status": "ok"}
