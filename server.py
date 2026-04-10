import subprocess
import sys
import os
import site
import importlib

def bootstrap_dependencies():
    core_deps = ["dotenv", "fastapi", "uvicorn", "pydantic", "google", "requests", "numpy"]
    missing = []
    for dep in core_deps:
        try:
            importlib.import_module(dep)
        except ImportError:
            missing.append(dep)
    
    if missing:
        print(f"Installing missing dependencies: {', '.join(missing)}...")
        # To be safe, we just run the full requirements.txt install
        if os.path.exists("requirements.txt"):
            subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
        else:
            # Fallback to manual if requirements.txt is missing
            subprocess.check_call([sys.executable, "-m", "pip", "install", "python-dotenv", "fastapi", "uvicorn", "pydantic", "google-genai", "requests", "numpy", "sentence-transformers", "faiss-cpu"])
        
        # Refresh sys.path
        importlib.invalidate_caches()
        user_site = site.getusersitepackages()
        if user_site not in sys.path:
            sys.path.append(user_site)
        print("Dependencies installed successfully.")

bootstrap_dependencies()

# Re-run original imports
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn

# Ensure environment variables are loaded
load_dotenv()

import json
import logging

from core.ai_engine.engine import AIEngine
from core.cache import get_cache, close_cache, make_search_cache_key, CACHE_ENABLED, CACHE_TTL

logger = logging.getLogger(__name__)

# ---------------------------------------------------------
# FASTAPI SERVER INITIALIZATION
# ---------------------------------------------------------

app = FastAPI(
    title="MCP Commerce Engine API",
    description="Production-ready multi-marketplace semantic search API",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allows all origins for local testing
    allow_credentials=False,
    allow_methods=["*"],  # Allows all methods
    allow_headers=["*"],  # Allows all headers
)

# Instantiate the AIEngine globally so FAISS memory state persists across all HTTP requests
print("Instantiating Global AIEngine...")
engine = AIEngine()

# ---------------------------------------------------------
# LIFECYCLE EVENTS
# ---------------------------------------------------------

@app.on_event("startup")
async def _startup():
    """Pre-warm the cache connection on server startup."""
    cache = await get_cache()
    print(f"[Cache] Backend initialised: {cache.backend_name} | enabled={CACHE_ENABLED} | TTL={CACHE_TTL}s")


@app.on_event("shutdown")
async def _shutdown():
    """Cleanly close the Redis connection (if open) on server shutdown."""
    await close_cache()
    print("[Cache] Connection closed.")


# ---------------------------------------------------------
# PYDANTIC SCHEMAS
# ---------------------------------------------------------

class SearchRequest(BaseModel):
    query: str
    history: list[dict] = []
    result_mode: str = "top_5_overall"
    item_condition: str = "any"
    min_price: float | None = None
    max_price: float | None = None

# ---------------------------------------------------------
# HTTP ENDPOINTS
# ---------------------------------------------------------

@app.get("/")
async def health_check():
    """
    Basic health check to verify backend server status.
    """
    cache = await get_cache()
    return {
        "status": "MCP Commerce Engine Online",
        "markets": ["Amazon", "eBay", "Walmart"],
        "cache": {
            "enabled": CACHE_ENABLED,
            "backend": cache.backend_name,
            "ttl_seconds": CACHE_TTL,
        }
    }


@app.post("/api/search")
async def search_markets(request: SearchRequest):
    """
    Core API endpoint accepting an incoming search query and routing it through
    the multi-marketplace MCP AI engine.

    Cache behaviour:
      - Cache key is derived from (query, result_mode, item_condition).
      - Only *product list* responses are cached (not conversational text replies).
      - history is intentionally excluded from the key — assumes history only
        affects intent resolution, not the final ranked product set.
      - Set CACHE_ENABLED=false in .env to disable caching entirely.
    """
    cache = await get_cache()
    cache_key = make_search_cache_key(
        request.query, 
        request.result_mode, 
        request.item_condition,
        request.min_price,
        request.max_price
    )

    # ── Cache read ──────────────────────────────────────────
    if CACHE_ENABLED:
        cached = await cache.get(cache_key)
        if cached is not None:
            logger.info("[Cache HIT] key=%s", cache_key)
            return cached  # Return the full cached response dict directly

    # ── Engine execution ────────────────────────────────────
    try:
        results, suggestion = engine.handle_input(
            request.query,
            history=request.history,
            result_mode=request.result_mode,
            item_condition=request.item_condition,
        )
        
        # Inject explicit prices if provided via API (overrides AI-parsed ones for precision)
        if request.min_price is not None or request.max_price is not None:
            # We apply them as final filters on the results
            if isinstance(results, list):
                from services.ranking.filters import filter_by_max_price
                if request.max_price is not None:
                    results = filter_by_max_price(results, request.max_price)
                if request.min_price is not None:
                    results = [r for r in results if float(r.get('price', 0) if isinstance(r, dict) else getattr(r, 'price', 0)) >= request.min_price]

        # Conversational / LLM output — NOT cached (non-deterministic)
        if isinstance(results, str):
            return {
                "type": "text",
                "message": results,
                "suggestion": suggestion
            }

        # Product ranking output
        if isinstance(results, list):
            serialized_data = []
            for item in results:
                if hasattr(item, "model_dump"):
                    serialized_data.append(item.model_dump())
                elif hasattr(item, "dict"):
                    serialized_data.append(item.dict())
                else:
                    serialized_data.append(dict(item) if hasattr(item, "__iter__") else item)

            response = {
                "type": "products",
                "data": serialized_data,
                "suggestion": suggestion
            }

            # ── Cache write ─────────────────────────────────
            if CACHE_ENABLED and serialized_data:
                await cache.set(cache_key, response)
                logger.info("[Cache SET] key=%s | items=%d | TTL=%ds", cache_key, len(serialized_data), CACHE_TTL)

            return response

        # Failsafe for unknown formats
        return {
            "type": "products",
            "data": [],
            "suggestion": suggestion
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Engine Error: {str(e)}")


@app.delete("/api/cache")
async def clear_cache():
    """
    Admin endpoint to flush the entire cache.
    Useful during development or after a data refresh.
    """
    cache = await get_cache()
    await cache.clear()
    return {"status": "cache cleared", "backend": cache.backend_name}


if __name__ == "__main__":
    # Launch Uvicorn strictly mapped to server:app
    uvicorn.run("server:app", host="0.0.0.0", port=8000, reload=True)
