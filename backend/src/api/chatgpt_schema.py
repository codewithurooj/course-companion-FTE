"""
Endpoint to serve the ChatGPT-specific OpenAPI schema.
Separate from FastAPI's auto-generated schema to expose only
the 8 tutoring endpoints with LLM-friendly descriptions.
"""
import json
import logging
from pathlib import Path

import yaml
from fastapi import APIRouter
from fastapi.responses import JSONResponse

logger = logging.getLogger(__name__)

router = APIRouter()

# Cache the parsed schema in memory
_cached_schema: dict | None = None

# Path to the ChatGPT OpenAPI YAML file
SCHEMA_PATH = Path(__file__).resolve().parent.parent.parent.parent / "chatgpt-app" / "openapi-chatgpt.yaml"


def _load_schema() -> dict:
    """Load and cache the ChatGPT OpenAPI schema from YAML."""
    global _cached_schema
    if _cached_schema is not None:
        return _cached_schema

    if not SCHEMA_PATH.exists():
        logger.error("ChatGPT OpenAPI schema not found at %s", SCHEMA_PATH)
        return {"error": "Schema file not found"}

    with open(SCHEMA_PATH, "r", encoding="utf-8") as f:
        _cached_schema = yaml.safe_load(f)

    logger.info("Loaded ChatGPT OpenAPI schema from %s", SCHEMA_PATH)
    return _cached_schema


@router.get("/openapi-chatgpt.json", include_in_schema=False)
async def get_chatgpt_openapi_schema():
    """Serve the ChatGPT-specific OpenAPI schema as JSON."""
    schema = _load_schema()
    return JSONResponse(content=schema)
