"""Includes all v1 routers. Feature routers are added per phase."""

from fastapi import APIRouter

from app.api.v1 import auth, chat, documents, employees, jobs, search

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(auth.router)
api_router.include_router(employees.router)
api_router.include_router(documents.router)
api_router.include_router(jobs.router)
api_router.include_router(search.router)
api_router.include_router(chat.router)
