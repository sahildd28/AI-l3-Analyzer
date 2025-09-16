import logging
from typing import Any, Dict

import requests
import uvicorn
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Test Orchestrator API",
    description="Orchestrates retrieval and reasoning calls for end-to-end tests",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Simple middleware to log incoming requests (method/path/headers) and response status.
    This helps when requests come through ngrok and you want to see what path and headers
    reached the local server without changing request bodies.
    """
    try:
        logger.info("Incoming request: %s %s", request.method, request.url.path)
        # log a subset of headers to avoid huge output
        hdrs = {k: v for k, v in request.headers.items() if k.lower() in ("host", "user-agent", "content-type", "authorization")}
        logger.info("Headers: %s", hdrs)
    except Exception:
        logger.exception("Error while logging request headers")

    response = await call_next(request)
    logger.info("Response: %s for %s %s", response.status_code, request.method, request.url.path)
    return response


@app.get("/")
def root():
    return {"message": "Test Orchestrator running", "status": "ok", "endpoints": ["/health", "/test"]}


class TestRequest(BaseModel):
    query: str
    top_k: int = 8


class TestResponse(BaseModel):
    query: str
    retrieval: Dict[str, Any]
    reasoning: Dict[str, Any]


@app.post("/test", response_model=TestResponse)
def run_test(request: TestRequest):
    """Call retrieval API then reasoning API and return combined result."""
    retr_url = "http://localhost:8002/retrieve"
    reason_url = "http://localhost:8003/analyze"

    try:
        logger.info("Calling retrieval API: %s", retr_url)
        r = requests.post(retr_url, json={"query": request.query, "top_k": request.top_k}, timeout=30)
    except requests.RequestException as e:
        logger.exception("Retrieval call failed")
        raise HTTPException(status_code=502, detail=f"Retrieval request failed: {e}")

    if r.status_code != 200:
        raise HTTPException(status_code=502, detail=f"Retrieval failed: {r.status_code} {r.text}")

    retrieval_data = r.json()

    reasoning_payload = {"query": request.query, "matches": retrieval_data.get("matches", [])}

    try:
        logger.info("Calling reasoning API: %s", reason_url)
        rr = requests.post(reason_url, json=reasoning_payload, timeout=60)
    except requests.RequestException as e:
        logger.exception("Reasoning call failed")
        raise HTTPException(status_code=502, detail=f"Reasoning request failed: {e}")

    if rr.status_code != 200:
        raise HTTPException(status_code=502, detail=f"Reasoning failed: {rr.status_code} {rr.text}")

    reasoning_data = rr.json()

    print('reasoning_data:', reasoning_data)
    return TestResponse(query=request.query, retrieval=retrieval_data, reasoning=reasoning_data)


@app.get("/health")
def health_check():
    return {"status": "healthy", "service": "test-orchestrator"}


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8004)
