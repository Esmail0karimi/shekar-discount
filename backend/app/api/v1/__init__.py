from fastapi import APIRouter

from app.api.v1 import admin, auth, discounts, engagement, ocr, products, review, sources, stores

api_router = APIRouter()
api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(stores.router, tags=["stores"])
api_router.include_router(products.router, tags=["products"])
api_router.include_router(discounts.router, tags=["discounts"])
api_router.include_router(sources.router, tags=["sources"])
api_router.include_router(review.router, tags=["review"])
api_router.include_router(admin.router, tags=["admin"])
api_router.include_router(ocr.router, tags=["ocr"])
api_router.include_router(engagement.router, tags=["engagement"])
