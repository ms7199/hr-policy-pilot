"""Retrieval evaluation over the Zentrova test questions: `make eval-retrieval`.

For every answerable question it checks whether a passage from the expected document
and section is retrieved, at each stage, so the weakest stage is visible:

    keyword (full text)  |  vector (pgvector)  |  fused (RRF)  |  reranked  |  final (threshold)

Unanswerable questions should end with nothing above the threshold ("ask HR").
Questions that need the employee's own records (leave balance, manager) are skipped:
they are answered from employee data in a later step, not from policies.

    python -m scripts.eval_retrieval [--no-rerank] [--candidates 20]
        [--reranker-model BAAI/bge-reranker-base --reranker-revision <hash>]
        [--threshold 0.3] [--k 5] [--record "note"] [--json out.json]
"""

import argparse
import asyncio
import csv
import json
import re
import statistics
import subprocess
import sys
import uuid
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.core.logging import configure_logging
from app.core.ml import ModelRegistry
from app.db.repositories import auth_repo, chunk_repo
from app.db.session import create_engine, create_session_factory
from app.db.tenant import bind_company
from app.retrieval.hybrid import FusedHit
from app.retrieval.reranker import Reranker
from app.retrieval.retriever import RetrievalResult, RetrievedChunk
from app.services import retrieval_service

DEFAULT_CSV = Path("data/Zentrova_HR_test_dataset/test_questions/test_questions.csv")
HISTORY = Path("docs/eval-history.md")
COUNTRIES = {"India": "IN", "United Kingdom": "GB", "UAE": "AE"}
DOC_CODE = re.compile(r"ZT-HR-\d+")
# Table/Figure numbers are not section numbers: "2.4 / Table 2" -> section 2.4 only.
TABLE_OR_FIGURE = re.compile(r"\b(?:table|figure)\s+\d+", re.IGNORECASE)
SECTION = re.compile(r"\b\d+(?:\.\d+)*\b")
STAGES = ("keyword", "vector", "fused", "reranked")


@dataclass(frozen=True, slots=True)
class Expected:
    doc_code: str
    sections: tuple[str, ...]  # empty = any section of the document counts


@dataclass(frozen=True, slots=True)
class Question:
    id: str
    text: str
    type: str
    country: str
    expected: tuple[Expected, ...]  # empty = unanswerable from the policies


@dataclass(slots=True)
class Outcome:
    question: Question
    ranks: dict[str, int | None] = field(default_factory=dict)  # stage -> first relevant rank
    doc_ranks: dict[str, int | None] = field(default_factory=dict)
    found: bool = False  # anything above the threshold
    final_relevant: bool = False  # a relevant passage above the threshold
    top_score: float = 0.0
    top_hit: str = ""
    timings: dict[str, float] = field(default_factory=dict)


class _NoRerank:
    """Keeps the fused order (used with --no-rerank to measure the stages before it)."""

    model_id = "none"

    def score(self, query: str, passages: list[str]) -> list[float]:
        return [1.0 for _ in passages]


# ---------------------------------------------------------------------- questions
def load_questions(path: Path, default_country: str) -> tuple[list[Question], int]:
    questions, skipped = [], 0
    with path.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            codes = DOC_CODE.findall(row["source_document"])
            if row["type"] != "unanswerable" and not codes:
                skipped += 1  # needs the employee's own records, not policies
                continue
            parts = [p.strip() for p in row["section"].split(";")]
            expected = []
            for i, code in enumerate(codes):
                part = parts[i] if len(parts) == len(codes) else row["section"]
                sections = tuple(SECTION.findall(TABLE_OR_FIGURE.sub("", part)))
                expected.append(Expected(code, sections))
            questions.append(
                Question(
                    id=row["id"],
                    text=row["question"],
                    type=row["type"],
                    country=COUNTRIES.get(row["country"], default_country),
                    expected=tuple(expected),
                )
            )
    return questions, skipped


def _section_matches(chunk_section: str | None, expected: str) -> bool:
    if not chunk_section:
        return False
    return chunk_section == expected or chunk_section.startswith(expected + ".")


def is_relevant(chunk: RetrievedChunk, question: Question, *, doc_only: bool = False) -> bool:
    for exp in question.expected:
        if chunk.doc_code != exp.doc_code:
            continue
        if doc_only or not exp.sections:
            return True
        if any(_section_matches(chunk.section_no, s) for s in exp.sections):
            return True
    return False


def first_rank(chunks: list[RetrievedChunk], question: Question, *, doc_only: bool) -> int | None:
    for rank, chunk in enumerate(chunks, start=1):
        if is_relevant(chunk, question, doc_only=doc_only):
            return rank
    return None


# ---------------------------------------------------------------------- run
async def evaluate(args: argparse.Namespace) -> int:
    base = get_settings()
    overrides: dict[str, object] = {"rerank_candidates": args.candidates or base.rerank_candidates}
    if args.threshold is not None:
        overrides["rerank_threshold"] = args.threshold
    if args.reranker_model:
        overrides["reranker_model"] = args.reranker_model
        overrides["reranker_model_revision"] = args.reranker_revision or "main"
    settings: Settings = base.model_copy(update=overrides)
    configure_logging(level="WARNING", json_logs=False)

    def no_rerank(_: Settings) -> Reranker:
        return _NoRerank()

    models = (
        ModelRegistry(settings, reranker_factory=no_rerank)
        if args.no_rerank
        else ModelRegistry(settings)
    )
    questions, skipped = load_questions(args.csv, args.default_country)
    engine = create_engine(settings)
    factory = create_session_factory(engine)
    outcomes: list[Outcome] = []
    try:
        async with factory() as session:
            login = await auth_repo.find_login(session, email=args.admin_email)
            if login is None:
                print(f"No account {args.admin_email}; run `make seed` and `make ingest`.")
                return 1
            company_id = login.company_id

        print(
            f"{len(questions)} questions ({skipped} skipped: need employee records). "
            f"Reranker: {'off' if args.no_rerank else settings.reranker_model}, "
            f"candidates {settings.rerank_candidates}, threshold {settings.rerank_threshold}\n"
        )
        for n, question in enumerate(questions, start=1):
            async with factory() as session:
                await bind_company(session, company_id)
                result = await retrieval_service.retrieve(
                    session,
                    settings,
                    models,
                    company_id=company_id,
                    country=question.country,
                    query=question.text,
                )
                by_id = await _load(session, company_id, [*result.keyword_ids, *result.vector_ids])
            outcomes.append(_score(question, result, by_id, args.k))
            print(f"\r  {n}/{len(questions)}", end="", flush=True)
        print("\n")
    finally:
        await engine.dispose()

    report = build_report(outcomes, args, settings)
    print(report)
    if args.json:
        args.json.write_text(json.dumps([_as_json(o) for o in outcomes], indent=2))
    if args.record:
        _append_history(report, args.record)
        print(f"\nAppended to {HISTORY}")
    return 0


async def _load(
    session: AsyncSession, company_id: uuid.UUID, ids: list[uuid.UUID]
) -> dict[uuid.UUID, RetrievedChunk]:
    """Metadata for the raw keyword/vector result ids (to judge those stages on their own)."""
    rows = await chunk_repo.get_with_documents(session, company_id=company_id, chunk_ids=ids)
    return {
        cid: retrieval_service.to_retrieved(chunk, doc, FusedHit(cid, 0.0, None, None))
        for cid, (chunk, doc) in rows.items()
    }


def _score(
    question: Question,
    result: RetrievalResult,
    by_id: dict[uuid.UUID, RetrievedChunk],
    k: int,
) -> Outcome:
    lists = {
        "keyword": [by_id[i] for i in result.keyword_ids if i in by_id],
        "vector": [by_id[i] for i in result.vector_ids if i in by_id],
        "fused": sorted(result.candidates, key=lambda c: c.rrf_score, reverse=True),
        "reranked": result.candidates,
    }
    outcome = Outcome(question=question, timings=result.timings_ms, found=result.found)
    for stage, chunks in lists.items():
        outcome.ranks[stage] = first_rank(chunks, question, doc_only=False)
        outcome.doc_ranks[stage] = first_rank(chunks, question, doc_only=True)
    outcome.final_relevant = any(is_relevant(c, question) for c in result.chunks)
    if result.candidates:
        top = result.candidates[0]
        outcome.top_score = top.rerank_score or 0.0
        outcome.top_hit = f"{top.doc_code} §{top.section_no or '-'}"
    return outcome


# ---------------------------------------------------------------------- report
def _pct(part: int, whole: int) -> str:
    return f"{100 * part / whole:.0f}%" if whole else "-"


def _hit(rank: int | None, k: int) -> bool:
    return rank is not None and rank <= k


def build_report(outcomes: list[Outcome], args: argparse.Namespace, settings: Settings) -> str:
    k = args.k
    answerable = [o for o in outcomes if o.question.expected]
    unanswerable = [o for o in outcomes if not o.question.expected]
    n = len(answerable)
    lines = [
        f"### Retrieval eval {datetime.now(UTC):%Y-%m-%d %H:%M} UTC ({_git_sha()})",
        "",
        f"- Questions: {n} answerable, {len(unanswerable)} unanswerable",
        f"- Reranker: {'off' if args.no_rerank else settings.reranker_model}, "
        f"candidates {settings.rerank_candidates}, threshold {settings.rerank_threshold}, "
        f"top_n {settings.rerank_top_n}",
        "",
        f"| Stage | Hit@1 | Hit@{k} | MRR@{k} | Right doc @{k} |",
        "|---|---|---|---|---|",
    ]
    stages = STAGES[:3] if args.no_rerank else STAGES
    for stage in stages:
        ranks = [o.ranks[stage] for o in answerable]
        mrr = sum(1 / r for r in ranks if r and r <= k) / n if n else 0.0
        lines.append(
            f"| {stage} | {_pct(sum(_hit(r, 1) for r in ranks), n)} "
            f"| {_pct(sum(_hit(r, k) for r in ranks), n)} | {mrr:.2f} "
            f"| {_pct(sum(_hit(o.doc_ranks[stage], k) for o in answerable), n)} |"
        )
    if not args.no_rerank:
        found_right = sum(o.final_relevant for o in answerable)
        rejected = sum(not o.found for o in unanswerable)
        lines += [
            "",
            f"- Final (above threshold): relevant passage for {_pct(found_right, n)} "
            f"of answerable; {_pct(rejected, len(unanswerable))} of unanswerable "
            "correctly found nothing",
            f"- Threshold sweep (answerable with a relevant passage kept / unanswerable "
            f"rejected): {_sweep(answerable, unanswerable)}",
        ]

    final_stage = stages[-1]
    by_type: dict[str, list[Outcome]] = defaultdict(list)
    for o in answerable:
        by_type[o.question.type].append(o)
    lines += ["", f"Hit@{k} by question type ({final_stage}):", ""]
    lines += [
        f"- {t}: {sum(_hit(o.ranks[final_stage], k) for o in os_)}/{len(os_)}"
        for t, os_ in sorted(by_type.items())
    ]

    lines += ["", "Latency per question (median / p95 ms):", ""]
    for stage in ("embed", "keyword", "vector", "rerank"):
        values = sorted(o.timings.get(stage, 0.0) for o in outcomes)
        if values:
            p95 = values[min(len(values) - 1, int(0.95 * len(values)))]
            lines.append(f"- {stage}: {statistics.median(values):.0f} / {p95:.0f}")

    misses = [o for o in answerable if not _hit(o.ranks[final_stage], k)]
    lines += ["", f"Misses at {final_stage}@{k} ({len(misses)}):", ""]
    for o in misses:
        want = "; ".join(
            f"{e.doc_code} §{','.join(e.sections) or '*'}" for e in o.question.expected
        )
        doc_note = "right doc" if _hit(o.doc_ranks[final_stage], k) else "wrong doc"
        lines.append(
            f"- {o.question.id} [{o.question.type}] {o.question.text[:70]} "
            f"-> want {want}; top {o.top_hit or '-'} ({doc_note})"
        )
    return "\n".join(lines)


def _sweep(answerable: list[Outcome], unanswerable: list[Outcome]) -> str:
    """How the final result changes with the threshold, using the top relevant score."""
    parts = []
    for threshold in (0.05, 0.1, 0.2, 0.3, 0.5):
        kept = sum(o.ranks["reranked"] is not None and o.top_score >= threshold for o in answerable)
        rejected = sum(o.top_score < threshold for o in unanswerable)
        parts.append(f"{threshold}: {kept}/{len(answerable)} · {rejected}/{len(unanswerable)}")
    return "; ".join(parts)


def _git_sha() -> str:
    """Short commit of the code being evaluated (read from .git: the image has no git)."""
    try:
        head = Path(".git/HEAD").read_text().strip()
        if head.startswith("ref: "):
            ref = Path(".git") / head.removeprefix("ref: ")
            head = ref.read_text().strip() if ref.exists() else _packed_ref(head[5:])
        dirty = " + uncommitted changes" if _has_changes() else ""
        return f"{head[:7]}{dirty}"
    except OSError:
        return "unknown commit"


def _packed_ref(ref: str) -> str:
    for line in Path(".git/packed-refs").read_text().splitlines():
        if line.endswith(f" {ref}"):
            return line.split()[0]
    return "unknown"


def _has_changes() -> bool:
    try:
        out = subprocess.run(
            ["git", "status", "--porcelain"],  # noqa: S607
            capture_output=True,
            text=True,
            check=True,
            timeout=5,
        )
        return bool(out.stdout.strip())
    except (OSError, subprocess.SubprocessError):
        return False  # no git binary in the container: can't tell


def _append_history(report: str, note: str) -> None:
    header = "# Eval history\n\nNewest last. Each entry is one `make eval-retrieval` run.\n"
    existing = HISTORY.read_text() if HISTORY.exists() else header
    HISTORY.write_text(f"{existing.rstrip()}\n\n{report.replace('### ', f'### {note} - ', 1)}\n")


def _as_json(o: Outcome) -> dict[str, object]:
    return {
        "id": o.question.id,
        "type": o.question.type,
        "question": o.question.text,
        "ranks": o.ranks,
        "doc_ranks": o.doc_ranks,
        "found": o.found,
        "final_relevant": o.final_relevant,
        "top_score": o.top_score,
        "top_hit": o.top_hit,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawTextHelpFormatter
    )
    parser.add_argument("--csv", type=Path, default=DEFAULT_CSV)
    parser.add_argument("--as", dest="admin_email", default="hr.admin@zentrova.example")
    parser.add_argument("--default-country", default="IN", help="for 'All'/'Other' questions")
    parser.add_argument("--k", type=int, default=5)
    parser.add_argument("--no-rerank", action="store_true", help="measure stages before rerank")
    parser.add_argument("--candidates", type=int, help="override RERANK_CANDIDATES")
    parser.add_argument("--threshold", type=float, help="override RERANK_THRESHOLD")
    parser.add_argument("--reranker-model")
    parser.add_argument("--reranker-revision")
    parser.add_argument("--record", metavar="NOTE", help=f"append the report to {HISTORY}")
    parser.add_argument("--json", type=Path, help="write per-question results")
    sys.exit(asyncio.run(evaluate(parser.parse_args())))
