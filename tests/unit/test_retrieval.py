"""Pure retrieval parts: RRF fusion, rerank selection, fake reranker."""

import uuid

import pytest

from app.retrieval.hybrid import rrf_fuse
from app.retrieval.reranker import FakeReranker
from app.retrieval.retriever import RetrievedChunk, select_reranked

A, B, C, D = (uuid.UUID(int=i) for i in range(1, 5))


def test_rrf_rewards_chunks_found_by_both_searches() -> None:
    fused = rrf_fuse([A, B, C], [C, D], k=60)
    assert fused[0].chunk_id == C  # 3rd + 1st beats a single 1st place
    by_id = {hit.chunk_id: hit for hit in fused}
    assert (by_id[C].keyword_rank, by_id[C].vector_rank) == (3, 1)
    assert by_id[A].vector_rank is None
    assert by_id[C].rrf_score == pytest.approx(1 / 63 + 1 / 61)
    assert len(fused) == 4  # every id once


def test_rrf_ties_keep_keyword_order_and_handle_empty_lists() -> None:
    assert [h.chunk_id for h in rrf_fuse([A], [B], k=60)] == [A, B]
    assert [h.chunk_id for h in rrf_fuse([], [B, A], k=60)] == [B, A]
    assert rrf_fuse([], [], k=60) == []


def _chunk(chunk_id: uuid.UUID) -> RetrievedChunk:
    return RetrievedChunk(
        chunk_id=chunk_id,
        document_id=uuid.UUID(int=99),
        doc_code="ZT-HR-002",
        title="Leave Policy",
        version="3.0",
        section_no="5.1",
        section_title="Earned leave",
        heading_path="Leave Policy v3.0 > 5. India > 5.1 Earned leave",
        page_start=None,
        page_end=None,
        country="IN",
        chunk_type="text",
        content="18 working days",
        keyword_rank=1,
        vector_rank=1,
        rrf_score=0.03,
    )


def test_select_reranked_orders_thresholds_and_limits() -> None:
    candidates = [_chunk(A), _chunk(B), _chunk(C), _chunk(D)]
    selected, scored = select_reranked(candidates, [0.2, 0.9, 0.5, 0.7], threshold=0.3, top_n=2)
    assert [c.chunk_id for c in selected] == [B, D]
    assert [c.chunk_id for c in scored] == [B, D, C, A]
    assert scored[-1].rerank_score == 0.2


def test_select_reranked_finds_nothing_below_threshold() -> None:
    selected, scored = select_reranked([_chunk(A)], [0.1], threshold=0.3, top_n=5)
    assert selected == []
    assert len(scored) == 1


def test_select_reranked_rejects_score_count_mismatch() -> None:
    with pytest.raises(ValueError, match="scores"):
        select_reranked([_chunk(A)], [], threshold=0.3, top_n=5)


def test_fake_reranker_scores_word_overlap() -> None:
    scores = FakeReranker().score("earned leave India", ["Earned leave in India", "UK pay"])
    assert scores == [1.0, 0.0]
    assert FakeReranker().score("", ["x"]) == [0.0]
