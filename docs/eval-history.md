# Eval history

Newest last. Retrieval runs come from `make eval-retrieval` over
`data/Zentrova_HR_test_dataset/test_questions/test_questions.csv` (65 answerable questions,
5 unanswerable; 3 that need the employee's own records are skipped). A hit means a passage
from the expected document **and section** was retrieved (documents with only a table or
figure reference count at document level). Hardware: dev Mac, Intel, Docker with 16 threads.

## 2026-12-03: baseline, stages before reranking (`--no-rerank`)

| Stage | Hit@1 | Hit@5 | MRR@5 | Right doc @5 |
|---|---|---|---|---|
| keyword | 74% | 97% | 0.83 | 97% |
| vector | 82% | 97% | 0.88 | 98% |
| fused (RRF) | 78% | 98% | 0.87 | 98% |

Search latency: keyword 12 ms, vector 7 ms (median). One miss: Q25 "freelance work on
weekends" finds ZT-HR-005 instead of the Code of Conduct §3.

## 2026-12-03: bge-reranker-v2-m3 on the top 10 candidates

- Questions: 65 answerable, 5 unanswerable
- Reranker: BAAI/bge-reranker-v2-m3, candidates 10, threshold 0.3, top_n 6

| Stage | Hit@1 | Hit@5 | MRR@5 | Right doc @5 |
|---|---|---|---|---|
| keyword | 74% | 97% | 0.83 | 97% |
| vector | 82% | 97% | 0.88 | 98% |
| fused | 83% | 98% | 0.89 | 98% |
| reranked | 83% | 98% | 0.90 | 98% |

- Final (above threshold): relevant passage for 85% of answerable; 100% of unanswerable correctly found nothing
- Threshold sweep (answerable with a relevant passage kept / unanswerable rejected): 0.05: 63/65 · 3/5; 0.1: 61/65 · 4/5; 0.2: 61/65 · 5/5; 0.3: 57/65 · 5/5; 0.5: 53/65 · 5/5

Hit@5 by question type (reranked):

- calculation: 3/3
- chart: 4/4
- multi_doc: 2/2
- needs_employee_data: 1/1
- scanned_doc: 4/4
- table: 27/27
- text: 18/19
- version_trap: 5/5

Latency per question (median / p95 ms):

- embed: 229 / 912
- keyword: 12 / 22
- vector: 7 / 12
- rerank: 6214 / 17802

Misses at reranked@5 (1):

- Q25 [text] Can I do freelance work on weekends? -> want ZT-HR-003 §3; top ZT-HR-005 §5 (wrong doc)

**Conclusions**

- Weakest stage: **the reranker's cost, not quality.** Fused search already puts the right
  section in the top 5 for 98% of questions; reranking barely moves the ranking (MRR 0.89 to
  0.90) and costs 6.2 s median / 17.8 s p95 per question on CPU.
- The reranker's real job is the "contact HR" decision. Threshold **0.2** keeps 61/65
  answerable questions and rejects 5/5 unanswerable; 0.3 kept only 57/65. Default set to 0.2.
- Candidates cut from 40 to 10 (no quality loss, 4x less reranker work).
- Next: try `bge-reranker-base` (smaller) for latency; fix Q25 ("freelance work on weekends"
  lives under §3 *Conflicts of interest*, which never says "freelance", so neither search
  connects the two).
