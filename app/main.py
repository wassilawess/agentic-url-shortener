from fastapi import FastAPI
from app.db import init_db
from app.product_api import router as product_router
from app.redirect_api import router as redirect_router
from app.agentic.api import router as agentic_router


def create_app() -> FastAPI:
    app = FastAPI(title="Agentic URL Shortener", version="0.1.0")
    init_db()
    app.include_router(product_router)
    app.include_router(redirect_router)
    app.include_router(agentic_router)

    @app.get("/health", tags=["system"])
    def health():
        return {"status": "ok", "service": "agentic-url-shortener"}

    return app


app = create_app()
