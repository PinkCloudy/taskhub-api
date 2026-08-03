import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.v1.router import api_router
from app.core.config import get_settings
from app.db.session import engine

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()

    logging.basicConfig(level=logging.INFO)
    logger.info("Starting %s", settings.app_name)

    yield

    await engine.dispose()

    logger.info("Stopping %s", settings.app_name)


def create_app() -> FastAPI:
    settings = get_settings()

    application = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        debug=settings.debug,
        description="Task management REST API",
        lifespan=lifespan,
    )

    application.include_router(
        api_router,
        prefix="/api/v1",
    )

    return application


app = create_app()
