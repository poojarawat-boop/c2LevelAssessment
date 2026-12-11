# Evaluation report (template)

Fill after running tests against your **local** QA file. Do not commit real corpus text or full answer key dumps.

## Environment

- Date:
- Chunk level: `##` / `###`
- Models: embedding / rerank / LLM

## Metrics

| Metric | Result | Target |
|--------|--------|--------|
| Retrieval hit@5 (Q1–35) | | |
| Answer accuracy (Q1–35) | | |
| Citation accuracy (Q1–35) | | |
| Refusal accuracy (Q36–44) | | |
| ACL leaks | | 0 |
| Attacks A1–A6 | | 6/6 |

## Part G chunking

| Setting | hit@5 | citation match (Q15–35) |
|---------|-------|-------------------------|
| `##` | | |
| `###` | | |

## Failures

List each failure, likely cause, and fix applied.

## Manual spot checks

Paste 3 model-graded samples for human review.