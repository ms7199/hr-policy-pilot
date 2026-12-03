"""File storage for uploaded originals and parsed outputs (local disk now, Supabase later)."""

from app.storage.base import FileStorage
from app.storage.factory import create_storage

__all__ = ["FileStorage", "create_storage"]
