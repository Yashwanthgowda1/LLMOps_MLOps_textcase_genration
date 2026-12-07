from .assets import router as assets_router
from .billing import router as billing_router
from .claims import router as claims_router
from .catalog import router as catalog_router
from .risk import router as risk_router

__all__ = [
    "assets_router",
    "billing_router",
    "claims_router",
    "catalog_router",
    "risk_router",
]
