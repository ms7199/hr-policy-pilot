"""Includes all v1 routers. Feature routers are added per phase."""

from fastapi import APIRouter

from app.api.v1 import auth, documents, employees, jobs

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(auth.router)
api_router.include_router(employees.router)
api_router.include_router(documents.router)
api_router.include_router(jobs.router)
