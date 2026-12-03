"""Pick the storage backend from settings."""

from app.core.config import Settings
from app.storage.base import FileStorage
from app.storage.local import LocalFileStorage


def create_storage(settings: Settings) -> FileStorage:
    if settings.storage_backend == "local":
        return LocalFileStorage(settings.local_storage_path)
    # Supabase Storage is added with deployment (phase 8).
    raise NotImplementedError("STORAGE_BACKEND=supabase is not implemented yet")
