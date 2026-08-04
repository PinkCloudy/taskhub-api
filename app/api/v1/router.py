from fastapi import APIRouter

from app.api.v1.endpoints import (
    auth,
    health,
    projects,
    users,
    workspaces,
)

api_router = APIRouter()

api_router.include_router(health.router)
api_router.include_router(auth.router)

api_router.include_router(
    users.router,
    prefix="/users",
    tags=["Users"],
)

api_router.include_router(workspaces.router)
api_router.include_router(projects.router)
