import time
from collections import defaultdict

from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel

from app.core.jarvis import JarvisCore
from app.security.api_auth import authenticate_request


app = FastAPI(
    title="JARVIS",
    description="Agentic AI Operating System",
    version="0.1.0"
)


# ---------------------------------------------------------
# Rate Limiting
# ---------------------------------------------------------

RATE_LIMIT = 10
RATE_WINDOW_SECONDS = 60

_request_history = defaultdict(list)


def check_rate_limit(requester_id: str):
    """
    Allow a maximum of 10 requests per requester
    within a 60-second window.
    """

    now = time.time()

    # Remove requests outside the current time window
    _request_history[requester_id] = [
        timestamp
        for timestamp in _request_history[requester_id]
        if now - timestamp < RATE_WINDOW_SECONDS
    ]

    # Reject excessive requests
    if len(_request_history[requester_id]) >= RATE_LIMIT:
        raise HTTPException(
            status_code=429,
            detail="Rate limit exceeded."
        )

    # Record current request
    _request_history[requester_id].append(now)


# ---------------------------------------------------------
# JARVIS Core
# ---------------------------------------------------------

# Create the JARVIS system once when the API starts.
jarvis = JarvisCore()


# ---------------------------------------------------------
# Request Models
# ---------------------------------------------------------

class ProcessRequest(BaseModel):
    message: str


# ---------------------------------------------------------
# Root Endpoint
# ---------------------------------------------------------

@app.get("/")
def root(
    requester_id: str = Depends(authenticate_request)
):
    check_rate_limit(requester_id)

    return {
        "system": "JARVIS",
        "status": "online",
        "version": "0.1.0"
    }


# ---------------------------------------------------------
# Health Endpoint
# ---------------------------------------------------------

@app.get("/health")
def health(
    requester_id: str = Depends(authenticate_request)
):
    check_rate_limit(requester_id)

    return {
        "status": "healthy"
    }


# ---------------------------------------------------------
# Process Endpoint
# ---------------------------------------------------------

@app.post("/process")
def process(
    request: ProcessRequest,
    requester_id: str = Depends(authenticate_request)
):
    check_rate_limit(requester_id)

    return jarvis.process(
        user_message=request.message,
        requester_id=requester_id
    )