"""FastAPI application implementing the EEN /services endpoint (Appendix A)."""

import logging
from pathlib import Path
from typing import Annotated

import yaml
from fastapi import FastAPI, Query

from .converter import convert_all
from .enrichment import apply_enrichment, load_enrichment
from .loader import load_harvester_output
from .models import ServiceBundle

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="EOSC Finland Node - EDEN Export",
    description="Converts EDEN harvester DCAT output to EEN Service Bundle format",
    version="0.1.0",
)

# In-memory cache of converted service bundles
_bundles: list[ServiceBundle] = []


def _load_config() -> dict:
    config_path = Path(__file__).parent.parent / "config.yaml"
    with open(config_path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def _init_bundles() -> list[ServiceBundle]:
    config = _load_config()
    records = load_harvester_output(config["harvester_output_path"])
    bundles = convert_all(records, config)

    enrichment_path = Path(__file__).parent.parent / "enrichment.csv"
    enrichment = load_enrichment(str(enrichment_path))
    bundles = apply_enrichment(bundles, enrichment)

    logger.info("Initialized %d service bundles", len(bundles))
    return bundles


@app.on_event("startup")
async def startup():
    global _bundles
    _bundles = _init_bundles()


@app.get("/services")
def get_services(
    keyword: Annotated[str | None, Query(description="Keyword to refine the search")] = None,
    from_: Annotated[int, Query(alias="from", description="Starting index", ge=0)] = 0,
    quantity: Annotated[int, Query(description="Number of results to return", ge=1, le=500)] = 10,
    order: Annotated[str, Query(description="Sort order: asc or desc")] = "asc",
    sort: Annotated[str, Query(description="Field to sort by")] = "name",
) -> dict:
    """Get a list of Service profiles based on filters (EEN Appendix A)."""
    results = _bundles

    # Keyword filter: search in name, description, and tags
    if keyword:
        kw = keyword.lower()
        results = [
            b for b in results
            if kw in b.service.name.lower()
            or kw in b.service.description.lower()
            or (b.service.tags and any(kw in t.lower() for t in b.service.tags))
        ]

    # Sort
    if sort == "name":
        results = sorted(results, key=lambda b: b.service.name.lower(), reverse=(order == "desc"))
    elif sort == "id":
        results = sorted(results, key=lambda b: b.id, reverse=(order == "desc"))

    total = len(results)
    page = results[from_: from_ + quantity]
    to = min(from_ + quantity, total)

    return {
        "total": total,
        "from": from_,
        "to": to,
        "results": [b.model_dump(by_alias=True, exclude_none=True) for b in page],
    }
