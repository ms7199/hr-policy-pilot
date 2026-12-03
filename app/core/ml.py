"""Loads the heavy ML components once per process and shares them.

- Development: loaded on first use, so code reloads stay fast.
- Production (PRELOAD_MODELS=true): loaded at startup, so the first user doesn't wait.
Loading runs in a worker thread so the event loop keeps serving requests.
"""

import asyncio
from collections.abc import Callable

from app.core.config import Settings
from app.core.logging import get_logger
from app.ingestion.parser import DocumentParser, create_parser
from app.retrieval.embedder import Embedder, create_embedder
from app.retrieval.reranker import Reranker, create_reranker

log = get_logger(__name__)


class ModelRegistry:
    def __init__(
        self,
        settings: Settings,
        *,
        embedder_factory: Callable[[Settings], Embedder] = create_embedder,
        reranker_factory: Callable[[Settings], Reranker] = create_reranker,
        parser_factory: Callable[[Settings], DocumentParser] = create_parser,
    ) -> None:
        self._settings = settings
        self._embedder_factory = embedder_factory
        self._reranker_factory = reranker_factory
        self._parser_factory = parser_factory
        self._embedder: Embedder | None = None
        self._reranker: Reranker | None = None
        self._parser: DocumentParser | None = None
        self._lock = asyncio.Lock()

    @property
    def embedder_loaded(self) -> bool:
        return self._embedder is not None

    async def embedder(self) -> Embedder:
        if self._embedder is None:
            async with self._lock:
                if self._embedder is None:
                    log.info("model_loading", component="embedder")
                    self._embedder = await asyncio.to_thread(self._embedder_factory, self._settings)
                    log.info("model_loaded", component="embedder", model=self._embedder.model_id)
        return self._embedder

    async def reranker(self) -> Reranker:
        if self._reranker is None:
            async with self._lock:
                if self._reranker is None:
                    log.info("model_loading", component="reranker")
                    self._reranker = await asyncio.to_thread(self._reranker_factory, self._settings)
                    log.info("model_loaded", component="reranker", model=self._reranker.model_id)
        return self._reranker

    async def parser(self) -> DocumentParser:
        if self._parser is None:
            async with self._lock:
                if self._parser is None:
                    log.info("model_loading", component="parser")
                    self._parser = await asyncio.to_thread(self._parser_factory, self._settings)
                    log.info("model_loaded", component="parser")
        return self._parser

    async def preload(self) -> None:
        await self.embedder()
        await self.reranker()
        await self.parser()
