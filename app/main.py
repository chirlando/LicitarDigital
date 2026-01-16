from fastapi import FastAPI

from app.api.routes import router
from app.core.config import get_settings
from app.core.db import Base, engine
from app.core.logging import configure_logging


def create_app() -> FastAPI:
    settings = get_settings()
    configure_logging(settings.log_level)

    app = FastAPI(title="Licitar Digital Partner Integration")

    @app.on_event("startup")
    def on_startup() -> None:
        Base.metadata.create_all(bind=engine)

    app.include_router(router)
    return app


app = create_app()
